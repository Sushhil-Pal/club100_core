"""Approved expert catalogue bootstrap; Administrator console only.
Simulation rolls back Item/service inserts; no image writes in simulation.
Existing commercial values are never overwritten. No expert assignments or slots created.
"""
ROWS = [('Dietician Consultation', 'DIET-CONSULT', 'Wellness', 30, 499, 'CLUB100-DIET-CONSULT', 'Individual online consultation with a nutrition expert.', 'expert-nutrition.webp', '9ec6b838887e24eceafb261171e629e3abac753ceb0360f17924982e3e5e73ef'), ('Personal Fitness Coaching', 'FITNESS-CONSULT', 'Fitness', 30, 499, 'CLUB100-FITNESS-CONSULT', 'Individual exercise guidance and technique feedback.', 'expert-fitness-coach.webp', 'd1227374ca6dbf034b9e8769cce1daef6ad4aedc8cc06362e44fa98a2e61036a'), ('Personal Yoga Session', 'YOGA-PERSONAL', 'Wellness', 45, 699, 'CLUB100-YOGA-PERSONAL', 'Individual yoga and mobility guidance.', 'expert-yoga.webp', 'd8e85168072599745366bca4df3c63835c531193c4f40c4fbec9b1538b87737e'), ('Personal Face Yoga Session', 'FACE-YOGA-PERSONAL', 'Wellness', 30, 499, 'CLUB100-FACE-YOGA-PERSONAL', 'Individual facial exercise and relaxation guidance.', 'expert-face-yoga.webp', 'ac28da3b2e54c534fe169867f9f80301dd7cf32d1ea9143abd4764284c3c788f')]


def setup_expert_catalogue(asset_dir, commit=False):
    import frappe
    import hashlib
    from pathlib import Path
    from frappe.utils.file_manager import save_file
    from club100_core.accounting.settlement import validate_membership_item
    from club100_core.api.expert_services import website_catalogue
    if frappe.local.site not in ('club100.local','club100') or frappe.session.user != 'Administrator':
        raise RuntimeError('Club100 Administrator console required')
    frappe.db.rollback()
    def require(ok, msg):
        if not ok:
            raise RuntimeError(msg)
    def verify_image(url, checksum):
        require(url.startswith('/files/') and Path(url).name == url[7:], 'Invalid image URL')
        path = Path(frappe.get_site_path('public','files',Path(url).name))
        require(path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest()==checksum, 'Image mismatch: '+url)
        require(frappe.db.exists('File', {'file_url':url,'is_private':0}), 'Public File record missing: '+url)
    try:
        require(frappe.db.exists('Item Group','Services') and frappe.db.exists('UOM','Nos'), 'Services Item Group / Nos UOM required')
        prepared=[]
        for name,code,category,duration,price,item,description,filename,checksum in ROWS:
            content=(Path(asset_dir)/filename).read_bytes()
            require(hashlib.sha256(content).hexdigest()==checksum,'Asset checksum mismatch: '+filename)
            if not frappe.db.exists('Item',item):
                frappe.get_doc(dict(doctype='Item',item_code=item,item_name='Club100 '+name,item_group='Services',stock_uom='Nos',is_stock_item=0,is_sales_item=1,is_purchase_item=0,standard_rate=0)).insert()
            validate_membership_item(item)
            require(frappe.db.get_value('Item',item,'item_group')=='Services','Unexpected Item Group: '+item)
            existing=frappe.db.get_value('Club100 Expert Service',{'service_code':code},'name')
            require(not existing or existing==name,'Service code conflict: '+code)
            settings=dict(service_name=name,service_code=code,category=category,duration_minutes=duration,price=price,billing_item=item,delivery_mode='Online',status='Active',publish_to_app=1)
            if frappe.db.exists('Club100 Expert Service',name):
                doc=frappe.get_doc('Club100 Expert Service',name)
                require(all(doc.get(k)==v for k,v in settings.items()),'Existing service differs; review manually: '+name)
            else:
                doc=frappe.get_doc(dict(doctype='Club100 Expert Service',description=description,publish_to_website=0,**settings)).insert()
            if doc.service_image:
                verify_image(doc.service_image,checksum)
            prepared.append((doc,filename,content,checksum))
            print('VALIDATED:',name,duration,price,item)
        for doc,filename,content,checksum in prepared:
            if commit and not doc.service_image:
                file_doc=save_file(filename,content,doc.doctype,doc.name,is_private=0)
                verify_image(file_doc.file_url,checksum)
                doc.service_image=file_doc.file_url
            if not doc.publish_to_website or doc.has_value_changed('service_image'):
                doc.publish_to_website=1
                doc.save()
        public=website_catalogue()
        for name,code,category,duration,price,*_ in ROWS:
            matches=[r for r in public['services'] if r['code']==code]
            require(len(matches)==1 and matches[0]['durationMinutes']==duration and float(matches[0]['price'])==price,'Public catalogue mismatch: '+code)
            print(code,'bookingAvailable:',matches[0]['bookingAvailable'])
        if commit:
            frappe.db.commit()
            print('PASS: expert catalogue committed')
        else:
            frappe.db.rollback()
            print('PASS: simulation rolled back; no images written')
    except Exception:
        frappe.db.rollback()
        # Files written before a failed commit may remain; review manually.
        raise
