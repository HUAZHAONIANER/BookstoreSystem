import sys, os, werkzeug, threading
werkzeug.__version__ = getattr(werkzeug, "__version__", None) or "3.1.0"

class _M:
    class cursors:
        class DictCursor: pass
    class _mysql:
        class result: pass
        class connection: pass
    @staticmethod
    def connect(**kw):
        import mysql.connector as mc; c={}
        for k,v in kw.items():
            if k=="passwd": c["password"]=v
            elif k=="db": c["database"]=v
            elif k in ("cursorclass","use_unicode","read_default_file","sql_mode"): continue
            else: c[k]=v
        c.setdefault("charset","utf8"); c["autocommit"]=False
        raw = mc.connect(**c)
        class _C:
            def __init__(self,conn): self._c=conn
            def cursor(self,**kw): kw.setdefault("dictionary",True);kw.setdefault("buffered",True);return self._c.cursor(**kw)
            def commit(self): return self._c.commit()
            def rollback(self): return self._c.rollback()
            def close(self): return self._c.close()
        return _C(raw)
sys.modules["MySQLdb"] = _M()
sys.modules["MySQLdb.cursors"] = _M.cursors
sys.modules["_mysql"] = _M._mysql

class _FlaskMySQL:
    class MySQL:
        def __init__(self,app=None):
            self.app=app; self._local = threading.local()
            if app: self.init_app(app)
        def init_app(self,app): self.app=app
        @property
        def connection(self):
            import MySQLdb
            if not hasattr(self._local, "conn") or self._local.conn is None:
                self._local.conn = MySQLdb.connect(host=self.app.config.get("MYSQL_HOST","localhost"),user=self.app.config.get("MYSQL_USER","root"),passwd=self.app.config.get("MYSQL_PASSWORD",""),db=self.app.config.get("MYSQL_DB",""),port=self.app.config.get("MYSQL_PORT",3306))
                return self._local.conn
            try:
                self._local.conn._c.ping(reconnect=True, attempts=1)
                return self._local.conn
            except:
                try: self._local.conn._c.close()
                except: pass
                self._local.conn = MySQLdb.connect(host=self.app.config.get("MYSQL_HOST","localhost"),user=self.app.config.get("MYSQL_USER","root"),passwd=self.app.config.get("MYSQL_PASSWORD",""),db=self.app.config.get("MYSQL_DB",""),port=self.app.config.get("MYSQL_PORT",3306))
                return self._local.conn
sys.modules["flask_mysqldb"] = _FlaskMySQL()

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["DB_HOST"]="localhost"; os.environ["DB_USER"]="root"; os.environ["DB_PASSWORD"]="aptx4869"
os.environ["REDIS_URL"]="redis://127.0.0.1:6379/0"

# ===== Start MongoDB connection for data layer =====
from app import app
from mongo_setup import mongo_mgr
mongo_mgr.connect()

from mongo_data import mongo_data
mongo_data.connect()

# ===== Background: MySQL -> MongoDB sync (one-time, data not duplicated) =====
from nosql_sync import nosql_sync
nosql_sync.connect()
def _bg_sync():
    nosql_sync.sync_all()
    print(f"DB SYNC: {nosql_sync.stats}")
threading.Thread(target=_bg_sync, daemon=True).start()

import routes_national
import routes_mongo
import routes_cache
print("SERVER starting on http://127.0.0.1:5000")
app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False, threaded=True)
