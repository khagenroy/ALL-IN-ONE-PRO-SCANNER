# VERSION: gunicorn.conf.py v1 (12 Dec 2026) - gunicorn reads this file by itself from the repo folder; it starts the scanner's token renewal in every worker (dhan_token_renew.py). Nothing else in it.
def post_worker_init(worker):
    try:
        import dhan_token_renew
        dhan_token_renew.start()
    except Exception as e:      # never stop the scanner because of this
        print("[tokenrenew] not started:", e, flush=True)
