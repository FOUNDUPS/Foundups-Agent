'use strict';
const el = id => document.getElementById(id);
const usd = cents => (cents / 100).toLocaleString('en-US', {style:'currency',currency:'USD'});
const fields = {
  yards: [['oak','Oak',15],['elm','Elm',12],['ash','Ash',9]],
  orders: [['rate','Cents per dozen',600],['regular','Neighbor dozens',2],['host','Host dozens',1]],
  costs: [['feed','Feed',420],['coop','Coop supplies',180],['minutes','Care minutes',30],
    ['wage','Cents per hour',1200],['delivery','Delivery',200],['compute','Compute',50]]
};
for (const [group, items] of Object.entries(fields)) {
  for (const [id, name, value] of items) {
    const label = document.createElement('label');
    label.textContent = name;
    const input = document.createElement('input');
    Object.assign(input, {id, type:'number', required:true, min:0, max:group==='yards'?21:99999, defaultValue:value});
    label.append(input);
    el(group).append(label);
  }
}
const names = ['Oak','Elm','Ash'];
let used = 0, sales = 0, shift = 0, last;
function log(message) {
  const item = document.createElement('li');
  item.textContent = message;
  el('history').prepend(item);
}
function render() {
  const form = el('plan');
  const valid = form.checkValidity();
  form.querySelector('[type=submit]').disabled = true;
  el('repeat').disabled = !last;
  el('rota').innerHTML = ['Feed','Clean','Deliver'].map((task,i) =>
    '<div class="row">'+task+'<b>'+names[(i+shift)%3]+'</b></div>').join('');
  if (!valid) {
    for (const id of ['stock','price','labor']) el(id).textContent = '';
    el('results').textContent = 'Use whole numbers from 0 to 21 per yard and 0 to 99,999 elsewhere.';
    return;
  }
  const {oak,elm,ash,rate,regular,host,feed,coop,minutes,wage,delivery,compute} =
    Object.fromEntries(Array.from(form.querySelectorAll('input'), field => [field.id,field.valueAsNumber]));
  const eggs = oak+elm+ash;
  const available = Math.floor(eggs/12)-used;
  const qty = regular+host;
  const price = Math.ceil(rate/2);
  const revenue = regular*rate+host*price;
  const labor = Math.ceil(minutes*wage/60);
  const total = feed+coop+labor+delivery+compute;
  el('stock').textContent = available<0 ? 'Harvest below committed orders.' :
    available+' dozen available · '+eggs%12+' loose eggs';
  el('price').textContent = 'Host price '+usd(price)+' per dozen · Next order '+usd(revenue);
  el('labor').textContent = 'Care time valued at '+usd(labor);
  if (qty>available) {
    el('results').textContent = 'Short by '+(qty-available)+' dozen. Adjust the order or harvest.';
    return;
  }
  const rows = [['Dozens',used+qty],['Sales',usd(sales+revenue)],['Expenses',usd(total)],
    ['Cost per dozen',used+qty ? usd(Math.ceil(total/(used+qty))) : '—'],['Balance',usd(sales+revenue-total)]];
  el('results').innerHTML = rows.map(([name,value]) =>
    '<div class="row">'+name+'<b>'+value+'</b></div>').join('');
  form.querySelector('[type=submit]').disabled = !qty;
  return qty ? {qty,revenue,regular,host} : null;
}
el('plan').oninput = render;
el('plan').onsubmit = event => {
  event.preventDefault();
  const order = render();
  if (!order) return;
  last = order;
  sales += last.revenue;
  used += last.qty;
  log(last.regular+' neighbor · '+last.host+' host · '+usd(last.revenue));
  el('regular').value = el('host').value = 0;
  render();
};
el('repeat').onclick = () => {
  el('regular').value = last.regular;
  el('host').value = last.host;
  render();
};
el('rotate').onclick = () => {
  shift = (shift+1)%3;
  log(names[shift]+' takes the feed shift.');
  render();
};
el('plan').onreset = () => {
  used = sales = shift = 0;
  last = null;
  el('history').replaceChildren();
  queueMicrotask(render);
};
render();
if ('serviceWorker' in navigator) navigator.serviceWorker.register('./sw.js');
