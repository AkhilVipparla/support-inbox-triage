"""A single offline HTML page where the team approves, edits or rejects."""
from html import escape

STYLE = """
body{font:15px/1.45 system-ui,sans-serif;max-width:820px;margin:24px auto;padding:0 16px;color:#1d1d1f}
article{border:1px solid #ccc;border-left-width:6px;border-radius:6px;padding:12px 16px;margin:14px 0}
article.urgent{border-left-color:#c0392b} article.normal{border-left-color:#2c6fbb}
h2{font-size:16px;margin:0 0 6px} .meta{color:#555;font-size:13px}
blockquote{margin:8px 0;padding:6px 10px;background:#f4f4f5;white-space:pre-wrap}
textarea{width:100%;box-sizing:border-box;font:inherit}
.row{display:flex;gap:8px;margin-top:8px;flex-wrap:wrap} input{flex:1;min-width:180px}
.bar{position:sticky;top:0;background:#fff;padding:10px 0;border-bottom:1px solid #ccc}
"""

SCRIPT = """
const KEY = "triage-review";
const saved = JSON.parse(localStorage.getItem(KEY) || "{}");
const cards = [...document.querySelectorAll("article")];
function read(c) {
  const d = c.querySelector("textarea");
  return {id: c.dataset.id, verdict: c.querySelector("select").value,
          comment: c.querySelector("input").value,
          draft: d ? d.value : null, draft_edited: d ? d.value !== d.defaultValue : false};
}
function save() {
  const all = {};
  cards.forEach(c => all[c.dataset.id] = read(c));
  localStorage.setItem(KEY, JSON.stringify(all));
  const done = cards.filter(c => c.querySelector("select").value).length;
  document.getElementById("count").textContent = done + " of " + cards.length + " reviewed";
}
cards.forEach(c => {
  const s = saved[c.dataset.id];
  // Restore only if the email is unchanged since the decision was saved.
  if (s && s.source === c.dataset.source) {
    c.querySelector("select").value = s.verdict;
    c.querySelector("input").value = s.comment;
    const d = c.querySelector("textarea");
    if (d && s.draft !== null) d.value = s.draft;
  }
});
const base = read;
read = c => ({...base(c), source: c.dataset.source});
document.addEventListener("input", save);
save();
document.getElementById("export").onclick = () => {
  const blob = new Blob([JSON.stringify(cards.map(read), null, 2)], {type: "application/json"});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = "decisions.json"; a.click();
};
"""


def _card(r):
    e = lambda value: escape(str(value), quote=True)
    ticket = r["ticket"]
    facts = (f"{ticket['ticket']}: {ticket['product']}, {ticket['status']}, "
             f"visit {ticket['visit_date'] or 'none'} {ticket['slot'] or ''}") if ticket else "No matching ticket"
    related = f" · same ticket as {', '.join(r['related'])}" if r.get("related") else ""
    draft = (f'<label>Draft reply (not sent)<textarea rows="7">{e(r["draft"])}</textarea></label>'
             if r["draft"] else "")
    options = ["approve draft", "reject draft"] if r["draft"] else ["right queue", "wrong queue"]
    select = '<option value="">not reviewed</option>' + "".join(f"<option>{o}</option>" for o in options)
    source = f"{r['received']}|{r['subject']}|{r['body']}|{r['draft']}"
    return (
        f'<article class="{e(r["priority"])}" data-id="{e(r["id"])}" data-source="{e(source)}">'
        f"<h2>{e(r['id'])} · {e(r['queue'])} · {e(r['priority'])}</h2>"
        f"<div><strong>{e(r['reason'])}</strong></div>"
        f"<div class=meta>{e(r['received'])} · {e(facts)}{e(related)}</div>"
        f"<blockquote><strong>{e(r['subject'])}</strong>\n{e(r['body'])}</blockquote>{draft}"
        f'<div class=row><select aria-label="Verdict">{select}</select>'
        f'<input aria-label="Comment" placeholder="Correction or comment"></div></article>'
    )


def render_page(results):
    cards = "\n".join(_card(r) for r in results)
    return (
        '<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>Inbox review</title><style>{STYLE}</style></head><body>"
        "<div class=bar><strong>Inbox review</strong> · nothing on this page sends email · "
        '<span id=count></span> <button id=export>Download decisions</button></div>\n'
        f"{cards}\n<script>{SCRIPT}</script></body></html>\n"
    )
