"use strict";

const $ = id => document.getElementById(id);
const weekdays = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"];
const dayLength = 86400000;
const green = "#12685f", teal = "#76b7ac", yellow = "#e9aa29";
const points = {
  "Manhattan": [-74.075, 40.79], "Queens": [-73.813, 40.725],
  "Brooklyn": [-73.96, 40.641], "Bronx": [-73.86, 40.858],
  "Staten Island": [-74.15, 40.58]
};
let source, summary, tab;
const num = (v, digits = 0) => v == null ? "—" : v.toLocaleString("id-ID", {
  minimumFractionDigits: digits, maximumFractionDigits: digits
});
const dateFormat = new Intl.DateTimeFormat("id-ID", {day:"numeric", month:"short", timeZone:"UTC"});
const dateLabel = iso => dateFormat.format(new Date(iso));
const clock = hour => String(hour).padStart(2, "0") + ".00";
const maxBy = (rows, key) => rows.reduce((a,b) => a[key] >= b[key] ? a : b);
const set = (id, value) => { $(id).textContent = value; };

function totals() {
  return {trips:0, measured:0, cents:0, distance:0, seconds:0};
}
function averages(item) {
  const n = item.measured;
  item.usd = n ? item.cents / n / 100 : null;
  item.minutes = n ? item.seconds / n / 60 : null;
  item.miles = n ? item.distance / n / 100 : null;
  return item;
}

// Keep dates in UTC to preserve the civil dates stored in the New York dataset.
function aggregate() {
  const start = $("start").valueAsNumber, end = $("end").valueAsNumber;
  const first = +$("first").value, last = +$("last").value;
  const selected = new Set([...document.querySelectorAll("#regions :checked")].map(c => c.value));
  if (!$("filters").checkValidity() || end < start || first > last) {
    throw Error("Periksa tanggal dan jam. Awal rentang harus mendahului atau sama dengan akhirnya.");
  }
  if (!selected.size) throw Error("Pilih sedikitnya satu wilayah atau atur ulang filter.");
  const calendar = new Map(), frequency = Array(7).fill(0);
  const kind = $("kind").value;
  for (let ms = start; ms <= end; ms += dayLength) {
    const day = new Date(ms), weekday = (day.getUTCDay()+6)%7;
    if ((kind === "work" && weekday >= 5) || (kind === "weekend" && weekday < 5)) continue;
    const iso = day.toISOString().slice(0,10);
    calendar.set(iso, {iso, ms, weekday, ...totals()});
    frequency[weekday]++;
  }
  const kpi = totals(), byArea = new Map();
  const hours = Array.from({length:last-first+1}, (_,i) => ({hour:i+first, trips:0}));
  const heat = weekdays.map(() => hours.map(() => 0));
  for (const [iso, hour, area, trips, cents, distance, seconds] of source.hourly) {
    const day = calendar.get(iso);
    if (!day || !selected.has(area) || hour < first || hour > last) continue;
    if (!byArea.has(area)) byArea.set(area, {area,...totals()});
    for (const item of [kpi, day, byArea.get(area)]) {
      item.trips += trips;
      if (cents === null) continue;
      item.measured += trips;
      item.cents += cents;
      item.distance += distance;
      item.seconds += seconds;
    }
    hours[hour-first].trips += trips;
    heat[day.weekday][hour-first] += trips;
  }
  if (!kpi.trips) throw Error("Tidak ada perjalanan yang cocok. Perluas rentang atau atur ulang filter.");
  const daily = [...calendar.values()].map(averages);
  daily.forEach((d,i) => {
    const window = daily.slice(Math.max(0,i-6),i+1).filter(r => r.ms > d.ms - 7*dayLength);
    d.ma7 = window.reduce((sum,r) => sum+r.trips,0) / window.length;
  });
  const areas = [...byArea.values()].map(averages).sort((a,b) => b.trips - a.trips || a.area.localeCompare(b.area));
  const matrix = heat.flatMap((row,i) => frequency[i] ? [
    {label:weekdays[i], values:row.map(n => n / frequency[i])}
  ] : []);
  return {kpi:averages(kpi), daily, areas, hours, matrix, regions:selected.size};
}

function cards(id, fields) {
  $(id).replaceChildren(...fields.map(([label,value]) => {
    const item = document.createElement("div"), number = document.createElement("strong");
    number.textContent = value;
    item.append(label, number);
    return item;
  }));
}

function refresh() {
  if (!source) return;
  try {
    summary = aggregate();
  } catch (e) {
    summary = null;
    $("error").hidden = false;
    set("error", e.message);
    $("results").hidden = true;
    set("range", "Triwulan I 2024 · Waktu lokal New York");
    draw();
    return;
  }
  const {kpi,regions} = summary;
  $("error").hidden = true;
  $("results").hidden = false;
  set("range", dateLabel($("start").value)+" – "+dateLabel($("end").value)+" 2024 · "+regions+" wilayah · Waktu lokal New York");
  cards("metrics", [
    ["Total perjalanan",num(kpi.trips)],
    ["Rerata tagihan", kpi.measured ? "US$ "+num(kpi.usd,2) : "—"],
    ["Rerata durasi", kpi.measured ? num(kpi.minutes,1)+" mnt" : "—"],
    ["Rerata jarak", kpi.measured ? num(kpi.miles,2)+" mil" : "—"]
  ]);
  set("coverage", "Rata-rata memakai "+num(kpi.measured)+" perjalanan. Pengukuran kelompok di bawah 10 perjalanan disembunyikan.");
  draw();
}

function plot(id, traces, x, y, options = {}) {
  const axis = title => ({title:{text:title,font:{size:12}}, automargin:true, gridcolor:"#e8eff0", zeroline:false});
  const {xaxis,yaxis,...extra} = options;
  return Plotly.react($(id), traces, {
    width:$(id).clientWidth, height:320, margin:{l:44,r:15,t:20,b:44}, separators:",.",
    paper_bgcolor:"white", plot_bgcolor:"white", showlegend:false,
    font:{family:"system-ui, sans-serif",size:11,color:"#365562"},
    legend:{orientation:"h",y:1.14,x:0,font:{size:11}},
    xaxis:{...axis(x),showgrid:false,...xaxis}, yaxis:{...axis(y),...yaxis}, ...extra
  }, {responsive:false,displaylogo:false,displayModeBar:false,scrollZoom:false});
}
function line(name,x,y,color,width=2) {
  return {type:"scatter",mode:"lines+markers",name,x,y,marker:{size:4},line:{color,width},
    hovertemplate:"%{y:,.0f}<extra>"+name+"</extra>"};
}
const dateAxis = {type:"date",nticks:5,tickformat:"%d %b"};
function overview() {
  const {daily,hours,matrix,kpi} = summary;
  const dates = daily.map(d => d.iso), t = hours.map(h => h.hour);
  const peak = maxBy(daily,"trips"), busy = maxBy(hours,"trips");
  plot("trend", [
    {...line("Harian",dates,daily.map(d=>d.trips),teal,1.5), fill:"tozeroy", fillcolor:"rgba(118,183,172,.15)"},
    line("Rerata 7 hari",dates,daily.map(d=>d.ma7),green,3)
  ],"Tanggal","Perjalanan",{xaxis:{...dateAxis,rangeslider:{visible:dates.length>1,thickness:0.10}},hovermode:"x unified",showlegend:true});
  set("peak","Puncak pada "+dateLabel(peak.iso)+" dengan "+num(peak.trips)+" penjemputan. Garis tebal membantu membaca tren mingguan.");
  const hourAxis = {tick0:t[0],dtick:Math.ceil(t.length/6),range:[t[0]-.5,t.at(-1)+.5]};
  plot("hourly", [{type:"bar", x:t,y:hours.map(h=>h.trips), marker:{color:t.map(v=>v===busy.hour ? yellow : green)},
    hovertemplate:"Jam %{x}:00<br>%{y:,.0f} perjalanan<extra></extra>"}],"Jam lokal","Perjalanan",{xaxis:hourAxis});
  set("peak-hour","Pukul "+clock(busy.hour)+" mencakup "+num(100*busy.trips/kpi.trips,2)+"% volume terpilih. Periksa ketersediaan armada pada jam ini.");
  plot("heat", [{type:"heatmap", x:t, y:matrix.map(r=>r.label), z:matrix.map(r=>r.values),
    colorscale:[[0,"#f1f6f5"],[.25,"#bde2d9"],[.5,"#64b3a6"],[.75,"#198171"],[1,"#0b4447"]],
    xgap:2,ygap:2, colorbar:{thickness:11,title:{text:"Rerata"}},showscale:innerWidth>600,
    hovertemplate:"%{y}, jam %{x}:00<br>%{z:,.1f} perjalanan<extra></extra>"}],
    "Jam lokal","Hari",{xaxis:{...hourAxis,dtick:Math.ceil(t.length/(innerWidth>600?12:6))},yaxis:{autorange:"reversed"}});
  const best = maxBy(matrix.flatMap(row=>row.values.map((value,i)=>({day:row.label,hour:t[i],value}))),"value");
  set("peak-day",best.day+" pukul "+clock(best.hour)+" memiliki rata-rata tertinggi dengan "+num(best.value,1)+" perjalanan. Setiap sel dibagi jumlah kemunculan hari tersebut.");
}

function places() {
  const {areas,kpi} = summary;
  const lead = areas[0], reversed = [...areas].reverse();
  const palette = ["#e1ebeb","#b7dad3","#80c3b6","#388f84","#135f57","#084344"];
  const shapes = Object.entries(source.borders).map(([area,rings]) => {
    const trips = areas.find(d=>d.area===area)?.trips || 0;
    const coords = rings.flatMap(r=>[...r,[null,null]]);
    const shade = palette[Math.round(5*Math.log1p(trips)/Math.log1p(lead.trips))];
    return {type:"scatter",x:coords.map(p=>p[0]),y:coords.map(p=>p[1]),mode:"lines",line:{color:"white",width:1},
      fill:"toself",fillcolor:trips ? shade : "#eff1f2",hoveron:"fills",hoverinfo:"text",
      text:area+" · "+(trips ? num(trips)+" perjalanan" : "tanpa data terpilih")};
  });
  const annotations = Object.entries(points).map(([text,[x,y]])=>({text,x,y,showarrow:false,
    bgcolor:"rgba(255,255,255,.9)",borderpad:2,font:{size:10}}));
  plot("map",shapes,"","",{annotations,margin:{l:4,r:4,t:4,b:4},xaxis:{visible:false},yaxis:{visible:false,scaleanchor:"x",scaleratio:1.32}});
  const shares = reversed.map(a=>100*a.trips/kpi.trips);
  plot("areas",[{type:"bar",orientation:"h",x:shares,y:reversed.map(a=>a.area),marker:{color:green},
    text:shares.map(x=>x<.01 ? "<0,01%" : num(x,2)+"%"),textposition:"outside",cliponaxis:false,
    customdata:reversed.map(a=>a.trips),hovertemplate:"%{y}<br>%{customdata:,.0f} perjalanan<extra></extra>"}],
    "Pangsa (%)","",{xaxis:{range:[0,Math.max(...shares)*1.35],showgrid:true},yaxis:{showgrid:false}});
  set("lead",lead.area+" menyumbang "+num(100*lead.trips/kpi.trips,2)+"% penjemputan terpilih. Periksa setiap wilayah sebelum menggunakan rata-rata kota.");
  const valid = areas.filter(a=>a.measured);
  $("scatter").hidden = !valid.length;
  if (!valid.length) {
    set("longest","Kelompok terlalu kecil untuk menampilkan durasi dan tagihan.");
    return;
  }
  const longest = maxBy(valid,"minutes");
  plot("scatter",[{type:"scatter",mode:"markers+text",x:valid.map(a=>a.minutes),y:valid.map(a=>a.usd),
    text:valid.map(a=>a.area),textposition:"top center",cliponaxis:false,
    marker:{size:valid.map(a=>10+34*Math.sqrt(a.measured/Math.max(...valid.map(v=>v.measured)))),
      color:valid.map(a=>a===longest?yellow:green),opacity:.85},
    hovertemplate:"%{text}<br>%{x:.1f} menit · US$ %{y:.2f}<extra></extra>"}],
    "Durasi rata-rata (menit)","Tagihan rata-rata (USD)",{margin:{l:55,r:42,t:32,b:45}});
  set("longest","Durasi rata-rata terpanjang ada di "+longest.area+" ("+num(longest.minutes,1)+" menit). Setiap titik merangkum perjalanan terukur di satu wilayah.");
}

function forecast() {
  const {ridge,lag7} = source.model, rows = source.forecast;
  const x = rows.map(r=>r[0]), errors = rows.map(r=>r[3]-r[1]);
  cards("scores",[["MAE Ridge",num(ridge.mae,2)],["MAE mingguan",num(lag7.mae,2)],
    ["RMSE Ridge",num(ridge.rmse,2)],["RMSE mingguan",num(lag7.rmse,2)]]);
  plot("predictions",[
    line("Aktual",x,rows.map(r=>r[1]),green,3),
    line("Mingguan",x,rows.map(r=>r[2]),"#6e8daa"),
    line("Ridge",x,rows.map(r=>r[3]),"#c68111")
  ],"Tanggal uji","Perjalanan",{xaxis:dateAxis,hovermode:"x unified",showlegend:true});
  const improvement = 100*(1-Math.min(ridge.mae,lag7.mae)/Math.max(ridge.mae,lag7.mae));
  set("winner",(lag7.mae<ridge.mae?"Acuan mingguan":"Ridge")+" memiliki MAE "+num(improvement,1)+"% lebih rendah selama Maret. Uji kembali pada periode baru sebelum menyusun jadwal.");
  plot("residuals",[{type:"bar",x,y:errors,marker:{color:errors.map(v=>v<0?yellow:green)},
    hovertemplate:"%{x|%d %b}<br>%{y:,.0f} perjalanan<extra></extra>"}],
    "Tanggal uji","Galat (perjalanan)",{xaxis:dateAxis,yaxis:{zeroline:true}});
  const worst = maxBy(errors.map((v,i)=>({i,amount:Math.abs(v)})),"amount");
  set("worst","Galat absolut Ridge terbesar terjadi pada "+dateLabel(x[worst.i])+" dengan selisih "+num(worst.amount)+" perjalanan. Nilai aktual mencapai "+num(rows[worst.i][1])+".");
}

function details() {
  $("rows").replaceChildren(...summary.daily.map(d=>{
    const row = document.createElement("tr");
    for (const v of [d.iso,num(d.trips),num(d.usd,2),num(d.minutes,1),num(d.ma7,1)]) {
      row.insertCell().textContent = v;
    }
    return row;
  }));
}
function download() {
  if (!summary) return;
  const lines = summary.daily.map(d=>[d.iso,d.weekday+1,d.trips,d.usd,d.minutes,d.ma7].join(","));
  lines.unshift("day,dow,trips,usd,minutes,ma7");
  const url = URL.createObjectURL(new Blob(["\ufeff"+lines.join("\r\n")+"\r\n"], {type:"text/csv;charset=utf-8"}));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = "lintas-kota.csv";
  anchor.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}

const panels = {overview,places,forecast,details,demo:()=>{}};
function draw() {
  const hash = location.hash.slice(1);
  tab = Object.hasOwn(panels,hash) ? hash : "overview";
  for (const button of document.querySelectorAll("[data-tab]")) {
    button.setAttribute("aria-pressed",String(button.dataset.tab===tab));
  }
  const visible = tab==="demo" || (tab==="forecast" && source) || summary;
  for (const panel of document.querySelectorAll(".panel")) panel.hidden = panel.id!==tab || !visible;
  if (tab!=="demo") document.querySelector("video").pause();
  if (visible) panels[tab]();
}
function setup(data) {
  source = data;
  for (const name of Object.keys(points)) {
    const item = document.createElement("label"), box = document.createElement("input");
    box.type = "checkbox";
    box.value = name;
    box.defaultChecked = true;
    item.append(box,name);
    $("regions").append(item);
  }
  for (let i=0;i<24;i++) {
    $("first").add(new Option(clock(i),i,i===0,i===0));
    $("last").add(new Option(clock(i),i,i===23,i===23));
  }
  $("filters").addEventListener("change",refresh);
  $("filters").addEventListener("reset",()=>setTimeout(refresh,0));
  $("filters").addEventListener("submit",e=>e.preventDefault());
  $("csv").addEventListener("click",download);
  refresh();
}
$("toggle").addEventListener("click",()=>{
  const open = $("filters").classList.toggle("open");
  $("toggle").setAttribute("aria-expanded",String(open));
  set("toggle",open ? "Tutup" : "Filter");
});
for (const button of document.querySelectorAll("[data-tab]")) {
  button.addEventListener("click",()=>{
    history.pushState(null,"","#"+button.dataset.tab);
    draw();
  });
}
window.addEventListener("hashchange",draw);
let redrawTimer;
window.addEventListener("resize",()=>{
  clearTimeout(redrawTimer);
  redrawTimer = setTimeout(draw,120);
});
draw();
fetch("data.json").then(response=>{
  if (!response.ok) throw Error("Data tidak tersedia");
  return response.json();
}).then(setup).catch(error=>{
  $("error").hidden = false;
  set("error","Ringkasan gagal dimuat. Muat ulang halaman atau unduh data dari repositori.");
  console.error(error);
});
