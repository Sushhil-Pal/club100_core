"""Initial production fitness catalogue. Console use; rollback by default."""

def setup_fitness_catalogue(commit=False):
    import frappe
    if frappe.local.site != 'club100' or frappe.session.user != 'Administrator':
        raise RuntimeError('Production club100 Administrator console required')
    frappe.db.rollback()
    prices = {'Self': [799,699,599,499], 'Group': [1299,1099,999,899],
              'Group Plus': [1799,1599,1399,1199], 'Focus': [2499,2299,2099,1899],
              'Coach': [3499,3299,3099,2899]}
    programs = {'Everyday Fitness':'general-fitness', 'Weight Management':'weight-management',
                'Active 50+':'active-50', 'Sports Fitness':'sports-fitness',
                'Performance Training':'performance-training'}
    restricted = {('Sports Fitness','Self'), ('Performance Training','Self')}
    def require(condition, message):
        if not condition:
            raise RuntimeError(message)
    try:
        for program, code in programs.items():
            doc = frappe.get_doc('Club100 Program', program)
            require(doc.program_code == code and doc.status == 'Active', f'Program mismatch: {program}')
        for plan in prices:
            doc = frappe.get_doc('Club100 Plan', plan)
            require(doc.status == 'Active' and doc.publish_to_website == 1, f'Plan mismatch: {plan}')
            require(doc.membership_item and frappe.db.exists('Item', doc.membership_item), f'Missing item: {plan}')
        for plan, rates in prices.items():
            expected = dict(zip((1,3,6,12), rates))
            names = frappe.get_all('Club100 Plan Pricing', filters={'plan':plan}, pluck='name')
            require(len(names) <= 1, f'Duplicate pricing: {plan}')
            if names:
                doc = frappe.get_doc('Club100 Plan Pricing', names[0])
                actual = {int(r.duration_months):float(r.monthly_rate) for r in doc.duration_prices if r.enabled}
                require(doc.enabled and len(doc.duration_prices)==4 and actual==expected, f'Existing pricing differs: {plan}')
                print('UNCHANGED: Pricing', plan)
            else:
                frappe.get_doc({'doctype':'Club100 Plan Pricing','plan':plan,'enabled':1,
                    'duration_prices':[{'duration_months':m,'monthly_rate':r,'enabled':1} for m,r in expected.items()]}).insert()
                print('CREATED: Pricing', plan)
        for program in programs:
            for plan in prices:
                settings = dict(program=program, plan=plan, pricing_method='Default Plan Pricing',
                    publish_to_app=1, publish_to_website=1, accept_new_purchases=int((program,plan) not in restricted), accept_renewals=1)
                names = frappe.get_all('Club100 Program Offering', filters={'program':program,'plan':plan}, pluck='name')
                require(len(names)<=1, f'Duplicate offering: {program}/{plan}')
                if names:
                    doc=frappe.get_doc('Club100 Program Offering',names[0])
                    require(all(doc.get(k)==v for k,v in settings.items()) and not doc.duration_prices and not doc.billing_item, f'Existing offering differs: {program}/{plan}')
                    print('UNCHANGED:',program,'/',plan)
                else:
                    frappe.get_doc({'doctype':'Club100 Program Offering',**settings}).insert()
                    print('CREATED:',program,'/',plan)
        for dt in ('Club100 Plan Pricing','Club100 Duration Price','Club100 Program Offering'):
            print(dt, ':', frappe.db.count(dt))
        if commit:
            frappe.db.commit()
            print('PASS: Production catalogue committed')
        else:
            frappe.db.rollback()
            print('PASS: Simulation completed and rolled back')
    except Exception:
        frappe.db.rollback()
        raise
