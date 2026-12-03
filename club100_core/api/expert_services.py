"""Read-only appointment discovery; NOT a reservation or booking endpoint."""
import frappe
from frappe.utils import now_datetime
from datetime import date as Date, timedelta
from club100_core.api.member import _get_current_member
from club100_core.api.program_storefront import _public_image
from club100_core.api.expert_slots import slots, interval, clock, valid_duration, valid_price
from club100_core.api.appointment_conflicts import busy_appointments
from club100_core.accounting.settlement import validate_membership_item

SERVICE='Club100 Expert Service'
ASSIGN='Club100 Expert Service Assignment'
AVAIL='Club100 Expert Availability'

def _booking_enabled():
    # Keep booking strictly local until production rollout is approved.
    from club100_core.api.appointment_payments import enabled
    return bool(enabled())


def _eligible(service):
    if service.status!='Active' or not service.publish_to_app or service.delivery_mode!='Online': return False
    try:
        valid_duration(service.duration_minutes); valid_price(service.price); validate_membership_item(service.billing_item)
    except ValueError:
        return False
    return True

def _experts(service):
    ids={r.trainer for r in frappe.get_all(ASSIGN,filters={'expert_service':service,'enabled':1},fields=['trainer'])}
    if not ids: return []
    return frappe.get_all('Club100 Trainer',filters={'name':['in',sorted(ids)],'status':'Active','can_deliver_online':1},fields=['name','trainer_name','profile_photo'],order_by='trainer_name asc, name asc')

@frappe.whitelist(methods=['GET'])
def member_services():
    _get_current_member()
    result=[]
    for s in frappe.get_all(SERVICE,filters={'status':'Active','publish_to_app':1},fields=['name','service_name','service_code','category','description','service_image','duration_minutes','price','billing_item','delivery_mode','status','publish_to_app'],order_by='service_name asc'):
        if not _eligible(s): continue
        experts=_experts(s.name)
        if not experts: continue
        result.append({'id':s.name,'name':s.service_name,'code':s.service_code,'category':s.category,'description':s.description,'imageUrl':_public_image(s.service_image),'durationMinutes':valid_duration(s.duration_minutes),'price':str(valid_price(s.price).quantize(__import__('decimal').Decimal('0.01'))),'experts':[{'id':e.name,'name':e.trainer_name,'imageUrl':_public_image(e.profile_photo)} for e in experts]})
    return {'version':1,'currency':'INR','bookingEnabled':_booking_enabled(),'services':result}

@frappe.whitelist(allow_guest=True, methods=['GET'])
def website_catalogue():
    """Public commercial metadata only; slot discovery remains authenticated."""
    from urllib.parse import quote
    enabled = _booking_enabled()
    result = []
    fields = ['name','service_name','service_code','category','description','service_image',
              'duration_minutes','price','billing_item','delivery_mode','status','publish_to_app']
    for s in frappe.get_all(SERVICE, filters={'status':'Active','publish_to_website':1},
                            fields=fields, order_by='service_name asc'):
        try:
            duration, price = valid_duration(s.duration_minutes), valid_price(s.price)
        except ValueError:
            continue
        available = bool(enabled and _eligible(s) and _experts(s.name))
        result.append({'id':s.name,'code':s.service_code,'name':s.service_name,
                       'category':s.category,'description':s.description,
                       'imageUrl':_public_image(s.service_image),'durationMinutes':duration,
                       'price':format(price,'.2f'),'deliveryMode':s.delivery_mode,
                       'bookingAvailable':available,
                       'bookingPath':'/explore/experts/'+quote(s.name,safe='') if available else None})
    return {'version':1,'channel':'website','currency':'INR','bookingEnabled':enabled,'services':result}


def _booking_day(value, now):
    try:
        day=Date.fromisoformat(str(value))
    except (ValueError,TypeError):
        frappe.throw('Use a date in YYYY-MM-DD format.')
    if day<now.date() or day>now.date()+timedelta(days=30):
        frappe.throw('Choose a date within the next 30 days.')
    return day


def _discovery_context(service, trainer):
    if not frappe.db.exists(SERVICE,service): frappe.throw('Service unavailable.',frappe.PermissionError)
    s=frappe.get_doc(SERVICE,service)
    if not _eligible(s): frappe.throw('Service unavailable.',frappe.PermissionError)
    experts=_experts(service)
    if trainer:
        experts=[e for e in experts if e.name==trainer]
        if not experts: frappe.throw('Expert unavailable for this service.',frappe.PermissionError)
    return s, experts


def _windows(trainer):
    return frappe.get_all(AVAIL,filters={'trainer':trainer,'enabled':1},fields=['availability_type','weekday','exception_date','all_day','start_time','end_time','enabled'])


def _daily_slots(s, expert, day, now, windows):
    earliest=now.hour*3600+now.minute*60+now.second+1 if day==now.date() else 0
    sessions=frappe.get_all('Club100 Session',filters={'trainer':expert.name,'session_date':day,'docstatus':['!=',2],'status':['!=','Cancelled']},fields=['start_time','end_time'])
    try:
        available=slots(day,s.duration_minutes,windows,[interval(r) for r in sessions+busy_appointments(expert.name,day,now)],earliest)
    except ValueError:
        available=[]
    return [{'expertId':expert.name,'expertName':expert.trainer_name,'startTime':clock(start),'endTime':clock(end)} for start,end in available]


@frappe.whitelist(methods=['GET'])
def member_slots(service, date, trainer=None):
    _get_current_member()
    now=now_datetime()
    day=_booking_day(date,now)
    s,experts=_discovery_context(service,trainer)
    result=[]
    for e in experts:
        result.extend(_daily_slots(s,e,day,now,_windows(e.name)))
    return {'version':1,'date':day.isoformat(),'timezone':frappe.utils.get_system_timezone(),'bookingEnabled':_booking_enabled(),'slots':sorted(result,key=lambda r:(r['startTime'],r['expertId']))}


@frappe.whitelist(methods=['GET'])
def member_availability(service, trainer, from_date, to_date):
    """Read-only calendar summary, bounded to one expert and 31 dates."""
    _get_current_member()
    now=now_datetime()
    first,last=_booking_day(from_date,now),_booking_day(to_date,now)
    if not trainer or last<first: frappe.throw('Choose an expert and a valid date range.')
    s,experts=_discovery_context(service,trainer)
    expert=experts[0]
    windows=_windows(expert.name)
    days=[]
    for offset in range((last-first).days+1):
        day=first+timedelta(days=offset)
        available=_daily_slots(s,expert,day,now,windows)
        days.append({'date':day.isoformat(),'slotCount':len(available),'firstStartTime':available[0]['startTime'] if available else None})
    return {'version':1,'service':service,'expertId':trainer,'fromDate':first.isoformat(),'toDate':last.isoformat(),'timezone':frappe.utils.get_system_timezone(),'bookingEnabled':_booking_enabled(),'days':days}
