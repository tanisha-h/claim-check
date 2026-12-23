"""X-ray lens: move the cursor over a scanned label to reveal what the checker found."""
import base64, io, json
import streamlit as st

PAGE = """<style>body{margin:0;font-family:sans-serif}#w{position:relative;touch-action:none;cursor:crosshair;margin:auto}
#w img{width:100%;display:block;border-radius:10px}#base{filter:grayscale(1) brightness(.65)}
#top{position:absolute;inset:0;clip-path:circle(0)}#ring,#tip{position:absolute;pointer-events:none;display:none}
#ring{width:200px;height:200px;margin:-103px;border:3px solid #FFE08A;border-radius:50%}
#tip{background:#fff;color:#23260F;padding:8px 12px;border-radius:8px;border-left:6px solid;max-width:230px;font-size:13px;box-shadow:0 2px 10px #0006}</style>
<div id="w"><img id="base" src="SRC"><img id="top" src="SRC"><div id="ring"></div><div id="tip"></div></div>
<script>
const spots=DATA, W=IW, H=IH, $=i=>document.getElementById(i), w=$('w'), top_=$('top'), ring=$('ring'), tip=$('tip');
w.style.maxWidth=Math.min(W,560*W/H)+'px';
function move(e){const r=w.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top,k=W/r.width;
 top_.style.clipPath=`circle(100px at ${x}px ${y}px)`;
 ring.style.display='block';ring.style.left=x+'px';ring.style.top=y+'px';
 const s=spots.find(s=>x*k>=s.x0&&x*k<=s.x1&&y*k>=s.y0&&y*k<=s.y1);
 tip.style.display=s?'block':'none';
 if(s){tip.textContent=s.text;tip.style.borderColor=s.color;
  tip.style.left=Math.max(0,Math.min(x+15,r.width-250))+'px';tip.style.top=Math.max(0,Math.min(y+20,r.height-90))+'px';}}
w.onpointermove=w.onpointerdown=move;
w.onpointerleave=()=>{top_.style.clipPath='circle(0)';ring.style.display=tip.style.display='none'};
</script>"""

def uri(img):
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()

def build(img, spots):
    data = json.dumps(spots).replace("<", "\\u003c")
    return (PAGE.replace("IW", str(img.width)).replace("IH", str(img.height))
            .replace("DATA", data).replace("SRC", uri(img)))

def show(img, spots):
    st.caption("Move your cursor (or finger) over the image. Hover a box to see its verdict.")
    page = build(img, spots)
    if hasattr(st, "iframe"):
        st.iframe(page, height=580)
    else:
        import streamlit.components.v1 as components
        components.html(page, height=580)
