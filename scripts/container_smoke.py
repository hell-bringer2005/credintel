"""Verify the production image's persistence over replacement; no real user data."""
import json
import sys
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:10000/api/v1"
state = Path(sys.argv[2])
def request(method, path, payload=None, token=None):
    headers = {"Content-Type":"application/json"}
    if token: headers["Authorization"] = "Bearer " + token
    data = json.dumps(payload).encode() if payload is not None else None
    with urllib.request.urlopen(urllib.request.Request(BASE+path, data=data, method=method, headers=headers),timeout=30) as r:
        return json.load(r), r.headers

assert request("GET", "/health")[0]["status"] == "ok"
assert request("GET", "/cards")[0]["total"] >= 280
password = "container-test-password"
if sys.argv[1] == "create":
    reg, headers = request("POST", "/auth/register", {"email":"container@example.com","password":password,"full_name":"Container Test"})
    assert "Secure" in headers["Set-Cookie"]
    token = reg["access_token"]
    request("PUT","/auth/wallet",{"card_slugs":["hdfc-infinia-metal"]},token)
    doc, _ = request("POST","/policies/analyze-text",{"text":"Rent transactions do not earn reward points."},token)
    state.write_text(json.dumps({"token":token,"doc_id":doc["document_id"]}))
    state.chmod(0o600)
    print("PASS production container startup and data creation")
else:
    saved = json.loads(state.read_text())
    token, doc_id = saved["token"],saved["doc_id"]
    assert request("GET","/auth/wallet",token=token)[0]["card_slugs"] == ["hdfc-infinia-metal"]
    result, _ = request("POST","/policies/ask",{"document_id":doc_id,"question":"rent reward points"},token)
    assert result["citations"]
    assert request("DELETE","/auth/me",{"password":password},token)[0]["deleted"]
    print("PASS account, wallet and encrypted RAG survive container replacement")
