"""Pure slot calculation. All times are site-local, same-day half-open intervals."""
from datetime import time, timedelta
from decimal import Decimal, InvalidOperation

WEEKDAYS = ('Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday')

def valid_duration(value):
    try:
        n = Decimal(str(value))
        if not n.is_finite() or n != int(n) or not 15 <= n <= 180 or int(n) % 15:
            raise ValueError
        return int(n)
    except (ValueError, TypeError, InvalidOperation, OverflowError):
        raise ValueError('Duration must be 15–180 minutes in 15-minute increments.')

def valid_price(value):
    try:
        n = Decimal(str(value))
        if not n.is_finite() or not 0 < n <= 1000000 or n != n.quantize(Decimal('0.01')):
            raise ValueError
        return n
    except (ValueError, TypeError, InvalidOperation):
        raise ValueError('Price must be positive, at most INR 10 lakh, with two decimal places.')

def seconds(value):
    if isinstance(value, timedelta):
        n = value.total_seconds()
    elif isinstance(value, time):
        n = value.hour*3600 + value.minute*60 + value.second + value.microsecond/1000000
    else:
        try:
            v = time.fromisoformat(str(value)); n = seconds(v)
        except (ValueError, TypeError):
            raise ValueError('A valid time is required.')
    if not 0 <= n <= 86400 or n != int(n):
        raise ValueError('Invalid same-day time.')
    return int(n)

def interval(row):
    if row.get('all_day'):
        return (0,86400)
    a,b = seconds(row.get('start_time')), seconds(row.get('end_time'))
    if a >= b:
        raise ValueError('End time must be after start time; overnight windows are not supported.')
    return a,b

def validate_window(row):
    kind = row.get('availability_type')
    if kind == 'Weekly':
        if row.get('weekday') not in WEEKDAYS or row.get('exception_date'):
            raise ValueError('Weekly availability requires a weekday and no exception date.')
    elif kind in ('Date Block','Date Available'):
        if not row.get('exception_date') or row.get('weekday'):
            raise ValueError('Date exception requires a date and no weekday.')
    else:
        raise ValueError('Invalid availability type.')
    if row.get('all_day') and kind != 'Date Block':
        raise ValueError('All-day is only supported for date blocks.')
    start,end = interval(row)
    if kind != 'Date Block' and (start%900 or end%900):
        raise ValueError('Available windows must align to 15-minute increments.')

def merge(intervals):
    result=[]
    for a,b in sorted(intervals):
        if result and a <= result[-1][1]:
            result[-1]=(result[-1][0],max(b,result[-1][1]))
        else:
            result.append((a,b))
    return result

def slots(day, duration, windows, busy, earliest=0):
    duration=valid_duration(duration)*60
    weekly=[]; extra=[]; blocks=[]
    for row in windows:
        if not row.get('enabled'): continue
        kind=row.get('availability_type')
        if kind=='Weekly' and row.get('weekday')==WEEKDAYS[day.weekday()]: weekly.append(interval(row))
        elif str(row.get('exception_date'))==day.isoformat():
            if kind=='Date Block': blocks.append(interval(row))
            elif kind=='Date Available': extra.append(interval(row))
    blocked=merge(blocks+list(busy)); result=[]
    for a,b in merge(weekly+extra):
        for start in range(((max(a,earliest)+899)//900)*900,b-duration+1,900):
            end=start+duration
            if not any(start<y and end>x for x,y in blocked): result.append((start,end))
    return result

def clock(n):
    return f'{n//3600:02d}:{n%3600//60:02d}:{n%60:02d}'
