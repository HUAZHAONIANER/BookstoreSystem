"""
Standalone MiniRedis Server - 持久化的独立 Redis 服务
- 独立运行，不依赖 Flask
- 数据持久化到 disk (mini_redis_data.json)
- 启动时自动加载上次保存的数据
- 每 30 秒自动保存
"""
import socket, threading, time, json, re, os, sys, signal

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mini_redis_data.json")

class PersistentMiniRedis:
    def __init__(self, host="0.0.0.0", port=6379):
        self.host = host
        self.port = port
        self._store = {}
        self._expiry = {}
        self._sets = {}
        self._running = False
        self._sock = None
        self._load_from_disk()

    def _load_from_disk(self):
        try:
            if os.path.exists(DATA_FILE):
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self._store = data.get("store", {})
                    self._expiry = data.get("expiry", {})
                    # Convert string keys back to float
                    self._expiry = {k: float(v) for k, v in self._expiry.items()}
                    self._sets = data.get("sets", {})
                    # Convert list back to set
                    self._sets = {k: set(v) for k, v in self._sets.items()}
                    print(f"Loaded {len(self._store)} keys, {len(self._sets)} sets from disk")
        except Exception as e:
            print(f"No saved data or load error: {e}")
            self._store = {}
            self._expiry = {}
            self._sets = {}

    def _save_to_disk(self):
        try:
            data = {
                "store": self._store,
                "expiry": self._expiry,
                "sets": {k: list(v) for k, v in self._sets.items()}
            }
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f)
        except Exception as e:
            print(f"Save error: {e}")

    def _auto_save_loop(self):
        while self._running:
            time.sleep(30)
            if self._running:
                self._save_to_disk()

    def start(self):
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind((self.host, self.port))
        self._sock.listen(10)
        self._sock.settimeout(1)
        self._running = True
        threading.Thread(target=self._auto_save_loop, daemon=True).start()
        print(f"Persistent MiniRedis: {self.host}:{self.port}")
        print(f"Data file: {DATA_FILE}")
        try:
            while self._running:
                try:
                    conn, addr = self._sock.accept()
                    threading.Thread(target=self._handle, args=(conn,), daemon=True).start()
                except socket.timeout:
                    continue
        except KeyboardInterrupt:
            pass
        finally:
            self._save_to_disk()
            print("Server stopped, data saved")

    def _handle(self, conn):
        try:
            conn.settimeout(30)
            while True:
                buf = b""
                while True:
                    try:
                        c = conn.recv(65536)
                        if not c: return
                        buf += c
                        if buf.count(b"\r\n") >= 3: break
                    except socket.timeout: return
                while buf:
                    r, n = self._parse(buf)
                    if r is None: break
                    buf = buf[n:]
                    if not r: continue
                    cmd, args = r[0].upper(), r[1:]
                    out = self._exec(cmd, args)
                    if out is not None: conn.sendall(out)
        except: pass
        finally: conn.close()

    def _parse(self, data):
        try:
            t = data.decode("utf-8", errors="replace")
            if not t.startswith("*"): return None, 0
            ls = t.split("\r\n"); cnt = int(ls[0][1:]); res = []; i = 1
            for _ in range(cnt):
                if i >= len(ls): return None, 0
                if ls[i].startswith("$"):
                    bl = int(ls[i][1:]); i += 1
                    if i < len(ls): res.append(ls[i][:bl] if bl >= 0 else None)
                    i += 1
                else: i += 1
            return res, len("\r\n".join(ls[:i])) + 2
        except: return None, 0

    def _exec(self, cmd, args):
        self._gc()
        if cmd == "PING": return b"+PONG\r\n"
        if cmd in ("HELLO", "CLIENT", "SELECT", "CONFIG", "FLUSHDB", "FLUSHALL", "COMMAND"): return b"+OK\r\n"
        if cmd == "GET":
            k = args[0] if args else ""
            if k in self._expiry and time.time() > self._expiry[k]:
                self._store.pop(k, None); self._expiry.pop(k, None)
            v = self._store.get(k)
            return b"$-1\r\n" if v is None else b"$" + str(len(v)).encode() + b"\r\n" + v.encode("utf-8") + b"\r\n"
        if cmd == "SET":
            if len(args) >= 2:
                self._store[args[0]] = args[1]
                self._expiry.pop(args[0], None)
                if len(args) >= 4 and args[2].upper() == "EX":
                    try: self._expiry[args[0]] = time.time() + int(args[3])
                    except: pass
            return b"+OK\r\n"
        if cmd == "SETEX":
            if len(args) >= 3:
                self._store[args[0]] = args[2]
                self._expiry[args[0]] = time.time() + int(args[1])
            return b"+OK\r\n"
        if cmd == "DEL":
            cnt = 0
            for k in args:
                if k in self._store:
                    self._store.pop(k, None); self._expiry.pop(k, None); cnt += 1
            return b":" + str(cnt).encode() + b"\r\n"
        if cmd == "EXISTS":
            k = args[0] if args else ""; self._gc()
            return b":1\r\n" if k in self._store else b":0\r\n"
        if cmd == "KEYS":
            self._gc(); pat = args[0] if args else "*"
            ks = [k for k in self._store if self._match(k, pat)]
            r = b"*" + str(len(ks)).encode() + b"\r\n"
            for k in ks: kb = k.encode("utf-8"); r += b"$" + str(len(kb)).encode() + b"\r\n" + kb + b"\r\n"
            return r
        if cmd == "DBSIZE": self._gc(); return b":" + str(len(self._store)).encode() + b"\r\n"
        if cmd == "INFO": return b"$11\r\nredis_version:8.0\r\n"
        if cmd == "SADD":
            k = args[0] if args else ""
            if k not in self._sets: self._sets[k] = set()
            cnt = 0
            for v in args[1:]:
                if v not in self._sets[k]:
                    self._sets[k].add(v); cnt += 1
            return b":" + str(cnt).encode() + b"\r\n"
        if cmd == "SMEMBERS":
            k = args[0] if args else ""
            s = self._sets.get(k, set())
            r = b"*" + str(len(s)).encode() + b"\r\n"
            for v in s: vb = v.encode("utf-8"); r += b"$" + str(len(vb)).encode() + b"\r\n" + vb + b"\r\n"
            return r
        if cmd == "TTL":
            k = args[0] if args else ""
            if k not in self._expiry: return b":-1\r\n"
            ttl = int(self._expiry[k] - time.time())
            return b":" + str(max(0, ttl)).encode() + b"\r\n"
        return b"-ERR unknown command " + cmd.encode() + b"\r\n"

    def _gc(self):
        now = time.time()
        for k in [k for k, t in self._expiry.items() if t and now > t]:
            self._store.pop(k, None); self._expiry.pop(k, None)

    def _match(self, k, p):
        return p == "*" or re.match("^" + p.replace("*", ".*") + "$", k) is not None

if __name__ == "__main__":
    print("=== Persistent MiniRedis Server (Data Survives Restarts) ===")
    srv = PersistentMiniRedis()
    srv.start()
