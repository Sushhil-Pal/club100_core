"""Pure recommendation matching. Every configured condition must match."""
import json
from datetime import date
from decimal import Decimal, InvalidOperation


def goals(value):
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return set()
    return {v.strip().casefold() for v in value if isinstance(v, str) and v.strip()} if isinstance(value, list) else set()


def rule_goals(value):
    return {v.strip().casefold() for v in (value or '').splitlines() if v.strip()}


def age_on(birth, today):
    try:
        birth = date.fromisoformat(str(birth))
        years = today.year - birth.year - ((today.month, today.day) < (birth.month, birth.day))
        return years if 0 <= years <= 120 else None
    except (ValueError, TypeError):
        return None


def number(value):
    try:
        n = Decimal(str(value))
        return n if n.is_finite() else None
    except (InvalidOperation, ValueError, TypeError):
        return None


def validate_rule(r):
    if not str(r.get('recommendation_reason') or '').strip():
        raise ValueError('A member-facing reason is required.')
    if not r.get('recommended_program'):
        raise ValueError('A recommended program is required.')
    if r.get('existing_program') == r.get('recommended_program'):
        raise ValueError('The complementary program must differ from the target.')
    for lower, upper, ceiling in [('minimum_age','maximum_age',120), ('minimum_score','maximum_score',100)]:
        lo, hi = number(r.get(lower)), number(r.get(upper))
        if lo is None or hi is None or not (0 <= lo <= hi <= ceiling):
            raise ValueError(f'Invalid inclusive range: {lower}, {upper}.')
        if ceiling == 120 and (lo != int(lo) or hi != int(hi)):
            raise ValueError('Age bounds must be whole years.')
    priority = number(r.get('priority') or 0)
    if priority is None or priority < 0 or priority != int(priority):
        raise ValueError('Priority must be a nonnegative integer.')
    if not (rule_goals(r.get('fitness_goals')) or r.get('use_age') or r.get('assessment_category') or r.get('existing_program') or r.get('gender')):
        raise ValueError('At least one matching condition is required.')


def matches(r, member_goals, age, scores, active_programs, gender=None):
    validate_rule(r)
    if r.get('gender') and r['gender'] != gender:
        return False
    required = rule_goals(r.get('fitness_goals'))
    if required and not required.intersection(member_goals):
        return False
    if r.get('use_age') and (age is None or not number(r['minimum_age']) <= age <= number(r['maximum_age'])):
        return False
    category = str(r.get('assessment_category') or '').strip()
    if category:
        score = number(scores.get(category))
        if score is None or not number(r['minimum_score']) <= score <= number(r['maximum_score']):
            return False
    if r.get('existing_program') and r['existing_program'] not in active_programs:
        return False
    return True


def rank(rules, member_goals, age, scores, active_programs, owned, available, gender=None):
    grouped = {}
    for r in rules:
        target = r.get('recommended_program')
        if not r.get('enabled') or target in owned or target not in available:
            continue
        if not matches(r, member_goals, age, scores, active_programs, gender):
            continue
        row = grouped.setdefault(target, {'programId': target, 'priority': 0, 'reasons': []})
        row['priority'] = max(row['priority'], int(r.get('priority') or 0))
        reason = r['recommendation_reason'].strip()
        if reason not in row['reasons']:
            row['reasons'].append(reason)
    return sorted(grouped.values(), key=lambda r: (-r['priority'], -len(r['reasons']), r['programId'].casefold()))
