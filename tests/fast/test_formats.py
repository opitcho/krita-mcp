# SPDX-License-Identifier: MIT
import copy, json, pathlib
import pytest
from common import formats as f

D = pathlib.Path(__file__).parent.parent / "formats"
load = lambda n: json.loads((D / n).read_text())


def test_examples_are_valid():
    m = load("messages.json")
    [f.check_request(r) for r in m["requests"]]
    [f.check_reply(r) for r in m["replies"]]
    f.check_job(load("job.json"))
    s = load("stored.json")
    f.check_stored(s["index"], s["section"])


@pytest.mark.parametrize("change", [
    lambda j: j["items"][0]["pens"][0].pop(), lambda j: j["items"][0]["pens"][0].__setitem__(2, 1.2),
    lambda j: j["items"][0].__setitem__("color", "red"), lambda j: j["items"][1]["contours"][0].pop(),
    lambda j: j["items"][2]["matrix"].append(1), lambda j: j.pop("doc")])
def test_bad_jobs_are_refused(change):
    j = copy.deepcopy(load("job.json")); change(j)
    with pytest.raises(ValueError):
        f.check_job(j)


def test_bad_messages_and_strokes_are_refused():
    for bad in ({"id": "1", "ok": {}, "error": "x"}, {"id": "1"}, {"id": "1", "state": "busy"}):
        with pytest.raises(ValueError):
            f.check_reply(bad)
    s = load("stored.json"); s["section"]["strokes"][1]["n"] = 0
    with pytest.raises(ValueError):
        f.check_stored(s["index"], s["section"])
