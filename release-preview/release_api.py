import io, zipfile, base64, json, hashlib, os, sys, subprocess, tempfile
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = Path(__file__).resolve().parent
REQUIRED = ("execution", "report", "acceptance")
FIXTURES = {"complete": REQUIRED, "missing-acceptance": REQUIRED[:2]}
def evaluate(request):
    base = {"authority":"NONE","settlement":"NOT_EVALUATED"}
    if not isinstance(request,dict) or set(request)!={"fixture_id"} or not isinstance(request["fixture_id"],str) or request["fixture_id"] not in FIXTURES:
        return 400, dict(base,status="INVALID_REQUEST",kernel_executed=False,receipt=None)
    kinds=FIXTURES[request["fixture_id"]]
    if set(kinds)!=set(REQUIRED):
        return 200, dict(base,status="WITHHELD_NOT_RUN",kernel_executed=False,receipt=None)
    try:
        kernel=Path(os.environ["PAYGOD_KERNEL_DIR"]).resolve()
        cli=Path(os.environ["PAYGOD_CLI"]).resolve()
        facts={"subject":"public-demo-service","revision":1,"amount_minor":50000,"evidence":list(kinds)}
        raw=json.dumps(facts,sort_keys=True,separators=(",",":")).encode()
        inp={"service":{"source_sha256":hashlib.sha256(raw).hexdigest(),"subject":facts["subject"],"revision":1,"amount_minor":50000}}
        env=dict(os.environ,PAYGOD_STRICT="1",PAYGOD_CLOCK="2026-12-10T00:00:00Z")
        def run(args):
            return subprocess.run(args,check=True,capture_output=True,text=True,timeout=30,env=env).stdout
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); staged=root/"input.json"; out=root/"out"
            staged.write_text(json.dumps(inp))
            pack=HERE/"service-pack"
            admission=json.loads(run([sys.executable,str(kernel/"tools/eik_admit.py"),"--pack",str(pack),"--input",str(staged)]))
            if admission["status"]!="STRUCTURAL_ONLY_PASS": raise ValueError("admission")
            run([str(cli),"run","--pack",str(pack),"--input",str(staged),"--out",str(out)])
            raw_receipt=(out/"receipt.json").read_bytes()
            receipt=json.loads(raw_receipt)
            decisions=[json.loads(line)["data"] for line in (out/"ledger.jsonl").read_text().splitlines() if line.strip()]
            decisions=[d for d in decisions if "verdict" in d]
            if len(decisions)!=1 or decisions[0]["verdict"]!="deny" or decisions[0]["rule_name"]!="deny-service-research-only" or decisions[0]["input_hash"]!=receipt["input"]["canonical_hash"]: raise ValueError("decision")
            pin=hashlib.sha256(raw_receipt).hexdigest()
            run([sys.executable,str(kernel/"tools/verify_portable_evidence.py"),str(out),"--expect-receipt-sha256",pin])
            archive=io.BytesIO()
            with zipfile.ZipFile(archive,"w",compression=zipfile.ZIP_DEFLATED) as z:
                for p in sorted(out.rglob("*")):
                    if p.is_file() and not p.is_symlink():
                        z.write(p,"bundle/"+p.relative_to(out).as_posix())
                z.writestr("source.json",raw)
                z.writestr("input.json",staged.read_bytes())
                z.writestr("receipt.sha256",pin+"\n")
                z.writestr("README.txt","Synthetic research only. No payment authority. Receipt pin is producer supplied, not an independent commitment. Verify bundle with pinned Kernel verifier.\n")
            return 200,dict(base,status="RESEARCH_DENY",kernel_executed=True,verdict="deny",rule=decisions[0]["rule_name"],receipt_sha256=pin,receipt=receipt,receipt_base64=base64.b64encode(raw_receipt).decode('ascii'),bundle_base64=base64.b64encode(archive.getvalue()).decode('ascii'))
    except Exception:
        return 503,dict(base,status="UNAVAILABLE",kernel_executed=None,receipt=None)

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        assets={"/":"index.html","/index.html":"index.html","/integrations.json":"integrations.json","/solutions.json":"solutions.json"}
        if self.path not in assets:
            self.send_error(404); return
        body=(HERE/assets[self.path]).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8" if assets[self.path].endswith(".html") else "application/json")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def do_POST(self):
        if self.path!="/api/release/check":
            self.send_error(404); return
        try:
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<=1024: raise ValueError()
            request=json.loads(self.rfile.read(n))
        except (ValueError,UnicodeError):
            request=None
        status,result=evaluate(request)
        body=json.dumps(result).encode()
        self.send_response(status)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.end_headers(); self.wfile.write(body)

if __name__=="__main__":
    ThreadingHTTPServer(("127.0.0.1",8080),Handler).serve_forever()
