"""Small visual building blocks, so results can be seen instead of read."""
import html, re

def highlight(claim, words):
    out = html.escape(claim)
    if words:
        alt = "|".join(re.escape(w) for w in sorted(set(words), key=len, reverse=True))
        out = re.sub(rf"(?<!\w)({alt})(?!\w)",
                     r'<mark style="background:#FFE08A">\1</mark>', out, flags=re.I)
    return out

def gauge(score, color):
    return (f'<div title="Risk indicator, 0 to 100" style="width:110px;height:110px;border-radius:50%;'
            f'background:conic-gradient({color} {score}%,#E4E2CC 0);display:grid;place-items:center">'
            f'<div style="width:82px;height:82px;border-radius:50%;background:#FAF8EC;display:grid;'
            f'place-items:center;font:800 2rem sans-serif;color:{color}">{score}</div></div>')

def chips(checks):
    return "".join(f'<span style="display:inline-block;margin:3px;padding:2px 11px;border-radius:20px;'
                   f'border:1.5px solid {"#4A5B03" if ok else "#A8321C"};font-size:.85rem">'
                   f'{"✓" if ok else "✗"} {html.escape(name)}</span>' for name, ok in checks.items())

def bar(label, value, color):
    return (f'<div style="color:#23260F;margin:8px 0">{label}: <b>{value}</b>/100'
            f'<div style="background:#E4E2CC;border-radius:9px;height:16px">'
            f'<div style="width:{value}%;background:{color};height:16px;border-radius:9px"></div></div></div>')
