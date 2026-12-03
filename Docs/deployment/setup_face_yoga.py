"""Initial Face Yoga commercial activation; rollback simulation by default."""
def setup_face_yoga(commit=False):
    import frappe
    from club100_core.api import program_pricing as pricing
    from club100_core.api.program_catalogue import website_catalogue
    if frappe.local.site != 'club100' or frappe.session.user != 'Administrator':
        raise RuntimeError('Production club100 Administrator console required')
    frappe.db.rollback()
    name = 'Face Yoga & Natural Rejuvenation'
    expected = {1:1299, 3:1099, 6:999, 12:899}
    settings = dict(program=name, plan='Group', pricing_method='Default Plan Pricing',
                    publish_to_app=1, publish_to_website=1, accept_new_purchases=1, accept_renewals=1)
    def require(ok, message):
        if not ok:
            raise RuntimeError(message)
    try:
        doc = frappe.get_doc('Club100 Program', name)
        for field, value in dict(program_code='FACE-YOGA', program_delivery_model='Guided Program',
                delivery_mode='Online', default_cohort_capacity=10, sessions_per_week=3,
                session_duration_minutes=30, assessment_included=0, reassessment_included=0,
                personalized_guidance_enabled=0, payment_required=1).items():
            require(doc.get(field)==value, 'Unexpected programme field: '+field)
        require(bool(doc.storefront_image), 'Missing storefront image')
        require((doc.status, doc.publish_to_app) in [('Draft',0),('Active',1)], 'Unexpected publication state')
        diet = frappe.get_doc('Club100 Program','Personalized Diet & Nutrition')
        require(diet.status=='Draft' and not diet.publish_to_app, 'Diet & Nutrition must remain unpublished')
        plan = frappe.get_doc('Club100 Plan','Group')
        require(plan.status=='Active' and plan.plan_code=='group' and plan.delivery_type=='Live Online' and plan.publish_to_website, 'Group plan mismatch')
        default = pricing._unique('Club100 Plan Pricing', {'plan':'Group'})
        require(default.enabled and len(default.duration_prices)==4 and {int(r.duration_months):float(r.monthly_rate) for r in default.duration_prices if r.enabled}==expected, 'Group pricing differs from approved launch rates')
        names = frappe.get_all('Club100 Program Offering', filters={'program':name}, pluck='name')
        require(len(names)<=1, 'Unexpected multiple Face Yoga offerings')
        if names:
            offering = frappe.get_doc('Club100 Program Offering', names[0])
            require(all(offering.get(k)==v for k,v in settings.items()) and not offering.duration_prices and not offering.billing_item, 'Existing offering differs; no overwrite')
        else:
            offering = frappe.get_doc({'doctype':'Club100 Program Offering', **settings})
        if doc.status=='Draft':
            doc.status='Active'
            doc.publish_to_app=1
            doc.save()
        if not names:
            offering.insert()
        for months, rate in expected.items():
            quote = pricing.resolve_checkout(name,'Group',months)
            for channel in ('website','app'):
                pricing.require_eligibility(quote,channel)
            require(quote['monthly_equivalent']==rate and quote['amount_payable']==rate*months,'Unexpected quote')
            print(months,quote['monthly_equivalent'],quote['amount_payable'])
        rows = [r for r in website_catalogue()['offerings'] if r['program']['code']=='FACE-YOGA']
        require(len(rows)==1 and rows[0]['plan']['code']=='group' and rows[0]['checkoutAvailable'] and len(rows[0]['offers'])==4,'Website catalogue not ready; deploy dynamic catalogue code first')
        if commit:
            frappe.db.commit()
            print('PASS: Face Yoga commercial configuration committed')
        else:
            frappe.db.rollback()
            print('PASS: simulation rolled back')
    except Exception:
        frappe.db.rollback()
        raise
