"""Petit test de charge : N clients en parallele envoient des requetes pendant D secondes.

    python loadtest.py <host> [secondes] [clients] [ip] [port]
    ex : python loadtest.py flask-demo.localhost 20 32

Affiche : requetes/s, latence mediane et p95, nombre d'erreurs (codes != 200 ou coupure).
Avec --timeline, affiche aussi le nombre de succes/erreurs seconde par seconde (test de resilience).
"""
import http.client
import statistics
import sys
import threading
import time


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    timeline = "--timeline" in sys.argv
    host = args[0]
    duration = float(args[1]) if len(args) > 1 else 20
    clients = int(args[2]) if len(args) > 2 else 32
    ip = args[3] if len(args) > 3 else "127.0.0.1"
    port = int(args[4]) if len(args) > 4 else 80

    lat, lock = [], threading.Lock()
    per_sec: dict[int, list[int]] = {}
    errors = 0
    start = time.perf_counter()
    stop = start + duration

    def worker() -> None:
        nonlocal errors
        conn = None
        while time.perf_counter() < stop:
            t0 = time.perf_counter()
            ok = False
            try:
                if conn is None:
                    conn = http.client.HTTPConnection(ip, port, timeout=5)
                conn.request("GET", "/", headers={"Host": host})
                r = conn.getresponse()
                r.read()
                ok = r.status == 200
                if r.status != 200:
                    conn.close(); conn = None
            except Exception:
                if conn:
                    conn.close()
                conn = None
                time.sleep(0.05)
            dt = time.perf_counter() - t0
            sec = int(t0 - start)
            with lock:
                bucket = per_sec.setdefault(sec, [0, 0])
                if ok:
                    lat.append(dt); bucket[0] += 1
                else:
                    errors += 1; bucket[1] += 1

    threads = [threading.Thread(target=worker) for _ in range(clients)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    total = time.perf_counter() - start
    lat.sort()
    p95 = lat[int(len(lat) * .95) - 1] if lat else 0
    print(f"host={host} clients={clients} duree={total:.1f}s")
    print(f"succes={len(lat)} erreurs={errors} debit={len(lat) / total:.1f} req/s "
          f"latence_mediane={statistics.median(lat) * 1000 if lat else 0:.0f} ms p95={p95 * 1000:.0f} ms")
    if timeline:
        print("seconde : succes / erreurs")
        for s in sorted(per_sec):
            print(f"  {s:>3}s : {per_sec[s][0]:>4} / {per_sec[s][1]}")


if __name__ == "__main__":
    main()
