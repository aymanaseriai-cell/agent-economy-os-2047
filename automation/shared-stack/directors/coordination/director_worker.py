"""Offline director task executor. No external side effects or model calls."""
import argparse
import hashlib
import json
from html.parser import HTMLParser
from decimal import Decimal, InvalidOperation

class Page(HTMLParser):
    def __init__(self):
        super().__init__(); self.title = False; self.h1 = 0; self.description = False
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'title': self.title = True
        if tag == 'h1': self.h1 += 1
        if tag == 'meta' and a.get('name', '').lower() == 'description' and a.get('content', '').strip(): self.description = True

def run(director, payload):
    if not isinstance(payload, dict): raise ValueError('payload must be an object')
    kind = payload.get('kind')
    if director == 'marketing' and kind == 'web_quality':
        from web_quality import audit
        return audit(payload['html'])
    if director == 'marketing' and kind == 'seo_html':
        page = Page(); page.feed(payload['html'])
        return {'title_tag': page.title, 'h1_count': page.h1, 'meta_description': page.description}
    if director == 'sales' and kind == 'qualify_lead':
        fields = ('company', 'decision_owner', 'problem', 'timeline', 'budget')
        missing = [k for k in fields if not str(payload.get(k) or '').strip()]
        return {'complete': not missing, 'missing': missing, 'contacted': False}
    if director == 'technology' and kind == 'hash_text':
        return {'sha256': hashlib.sha256(payload['text'].encode()).hexdigest()}
    if director == 'finance' and kind == 'check_budget':
        try: cost, cap = (Decimal(str(payload[k])) for k in ('cost','cap'))
        except (InvalidOperation, KeyError): raise ValueError('unknown cost or cap') from None
        if not cost.is_finite() or not cap.is_finite() or min(cost,cap) < 0: raise ValueError('invalid cost or cap')
        return {'within_cap': cost <= cap, 'payment_authorized': False}
    if director == 'operations' and kind == 'validate_batch':
        from local_handoff import validate_job_id
        ids = payload['ids']
        if not isinstance(ids, list):
            raise ValueError('invalid IDs')
        for job_id in ids:
            validate_job_id(job_id)
        unique = len(set(ids))
        return {'count': len(ids), 'unique': unique, 'duplicates': len(ids) - unique}
    raise ValueError('unsupported director/task combination')

def work_one(db, owner, director, *, business=None):
    from local_handoff import claim, complete
    job = claim(db, owner, director, business=business)
    if job is None: return None
    try:
        result = {'ok': True, 'output': run(director, json.loads(job['payload']))}
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        result = {'ok': False, 'error': type(exc).__name__, 'manual_review': True}
    complete(db, job['id'], job['token'], result)
    return {'id': job['id'], **result}

def main():
    from local_handoff import connect
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db',required=True); p.add_argument('--owner',required=True)
    p.add_argument('--director',required=True,choices=['operations','technology','marketing','sales','finance'])
    a=p.parse_args(); db=connect(a.db)
    try: print(json.dumps(work_one(db,a.owner,a.director)))
    finally: db.close()

if __name__ == '__main__': main()
