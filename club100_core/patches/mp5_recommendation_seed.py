"""Opt-in seed; existing rules are never overwritten."""
import frappe

DEFAULTS = [
    ('MP5 General Fitness', 'Everyday Fitness', 'General Fitness', 'Matches your general fitness goal.', 20, False),
    ('MP5 Weight Management', 'Weight Management', 'Weight Management', 'Matches your weight management goal.', 30, False),
    ('MP5 Healthy Aging', 'Active 50+', '', 'Designed for fitness and mobility after 50.', 30, True),
    ('MP5 Sports Performance', 'Sports Fitness', 'Sports Performance', 'Matches your sports performance goal.', 30, False),
]


def run(apply=False, confirm_site=None):
    if frappe.session.user != 'Administrator':
        frappe.throw('Administrator required.', frappe.PermissionError)
    if type(apply) is not bool or (apply and confirm_site != frappe.local.site):
        frappe.throw('Explicit site confirmation required for apply.')
    planned, skipped = [], []
    for name, program, goals, reason, priority, age in DEFAULTS:
        if frappe.db.exists('Club100 Program Recommendation Rule', name) or not frappe.db.exists('Club100 Program', program):
            skipped.append(name)
            continue
        planned.append(name)
        if apply:
            frappe.get_doc(dict(doctype='Club100 Program Recommendation Rule', rule_name=name, recommended_program=program, enabled=1, priority=priority, fitness_goals=goals, use_age=int(age), minimum_age=50 if age else 0, maximum_age=120, minimum_score=0, maximum_score=100, recommendation_reason=reason)).insert()
    if apply:
        frappe.db.commit()
    return {'mode': 'apply' if apply else 'dry-run', 'created': len(planned) if apply else 0, 'planned': planned, 'skipped': skipped}
