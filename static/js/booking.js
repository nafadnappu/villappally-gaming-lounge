const dateInput=document.getElementById("booking-date"),grid=document.getElementById("availability"),selected=new Map();
const prices={pool:160,ps4:140,ps5:160},names={pool:"Pool",ps4:"PlayStation 4",ps5:"PlayStation 5"};
const money=n=>"₹"+n,key=(g,h)=>`${g}-${h}`;
function render(){const a=[...selected.values()].sort((x,y)=>x.hour-y.hour||x.game.localeCompare(y.game)),total=a.reduce((s,x)=>s+prices[x.game],0);
document.getElementById("total").textContent=money(total);document.getElementById("advance").textContent=money(Math.round(total*.25));
document.getElementById("selection-summary").textContent=a.length?a.map(x=>`${names[x.game]} ${String(x.hour).padStart(2,"0")}:00`).join(" · "):"No slots selected";
document.getElementById("items").value=JSON.stringify(a);document.getElementById("submit").disabled=!a.length;}
async function load(){selected.clear();render();grid.textContent="Checking slots…";try{const r=await fetch(`/api/availability?date=${encodeURIComponent(dateInput.value)}`),d=await r.json();if(!r.ok)throw Error(d.error||"Could not load availability");grid.innerHTML="";
for(const [game,label] of Object.entries(names)){const section=document.createElement("div");section.className="game-slots";const heading=document.createElement("div");heading.className="slot-heading";const b=document.createElement("b");b.textContent=label;const price=document.createElement("span");price.textContent=money(prices[game])+" / hour";heading.append(b,price);section.append(heading);const slots=document.createElement("div");slots.className="slot-grid";
d.hours.forEach(hour=>{const status=d.occupied[key(game,hour)],btn=document.createElement("button");btn.type="button";btn.className="slot";btn.textContent=String(hour).padStart(2,"0")+":00";
if(status){btn.disabled=true;btn.classList.add(status);btn.textContent+=status==="blocked"?" · Blocked":" · Booked";}else btn.addEventListener("click",()=>{const k=key(game,hour);if(selected.has(k)){selected.delete(k);btn.classList.remove("chosen");}else{selected.set(k,{game,hour});btn.classList.add("chosen");}render();});
slots.append(btn);});section.append(slots);grid.append(section);}}catch(e){grid.textContent=e.message;}}
dateInput.addEventListener("change",load);document.getElementById("booking-form").addEventListener("submit",e=>{if(!selected.size)e.preventDefault();else document.getElementById("items").value=JSON.stringify([...selected.values()]);});load();
