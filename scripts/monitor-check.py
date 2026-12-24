"""Run with loopback forwards for Grafana 3000 and Prometheus 9090."""

import base64
import json
import subprocess
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def query(path, **params):
    req = Request(path + "?" + urlencode(params))
    if ":3000/" in path:
        req.add_header("Authorization", "Basic " + auth)
    with urlopen(req, timeout=8) as response:
        return json.load(response)


raw = subprocess.check_output(
    [
        "kubectl",
        "-n",
        "monitoring",
        "get",
        "secret",
        "monitor-grafana",
        "-o",
        "jsonpath={.data.admin-password}",
    ]
)
auth = base64.b64encode(b"admin:" + base64.b64decode(raw)).decode()
g = "http://127.0.0.1:3000/api/"
dash = query(g + "dashboards/uid/opshub")["dashboard"]
print("Panels", len(dash["panels"]))
for panel in dash["panels"]:
    result = query(
        g + "datasources/proxy/uid/prometheus/api/v1/query",
        query=panel["targets"][0]["expr"],
    )
    print(panel["title"], len(result["data"]["result"]))
logs = query(
    g + "datasources/proxy/uid/opshub-logs/loki/api/v1/query_range",
    query='{service_name="opshub"} |= "route"',
    limit=5,
)
print("Log streams", len(logs["data"]["result"]))
