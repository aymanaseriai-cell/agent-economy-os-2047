"""Run a finite offline cycle for both businesses, with two local workers."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from local_handoff import connect
from director_worker import work_one

BUSINESSES = ('AEONOMY', 'Aseri Systems')
DIRECTORS = ('operations', 'technology', 'marketing', 'sales', 'finance')


def process_business(path, business, per_director):
    db = connect(path)
    results = []
    try:
        for _ in range(per_director):
            for director in DIRECTORS:
                result = work_one(db, f'local-cycle/{business}/{director}', director, business=business)
                if result is not None:
                    results.append({'id': result['id'], 'director': director, 'ok': result['ok']})
        return {'business': business, 'processed': len(results), 'failed': sum(not r['ok'] for r in results), 'jobs': results}
    finally:
        db.close()


def cycle(path, per_director=1):
    if not 1 <= per_director <= 80:
        raise ValueError('per-director limit must be 1..80')
    db = connect(path)
    db.close()
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(process_business, path, business, per_director) for business in BUSINESSES]
        return [f.result() for f in futures]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', required=True)
    parser.add_argument('--per-director', type=int, default=1)
    args = parser.parse_args()
    results = cycle(args.db, args.per_director)
    print(json.dumps(results, indent=2))
    return int(any(r['failed'] for r in results))


if __name__ == '__main__':
    raise SystemExit(main())
