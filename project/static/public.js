// PustakMandu frontend: functions below control the page and call Flask APIs.
'use strict';
let csrf = '';
const el = id => document.getElementById(id);
const safe = v => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
// api: page helper or user action.
async function api(url, options = {}) {
    const r = await fetch(url, { credentials: 'same-origin', ...options, headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf, ...(options.headers || {}) } });
    let d;
    try {
        d = await r.json();
    }
    catch {
        throw Error('Invalid server response.');
    }
    if (!r.ok)
        throw Error(d.error || 'Request failed.');
    return d;
}
// load: page helper or user action.
async function load() {
    try {
        csrf = (await api('/api/session')).csrf_token;
        const events = await api('/api/public/events');
        const list = el('event-list'), select = el('event-select');
        list.innerHTML = '';
        select.replaceChildren(new Option('Choose an upcoming event', ''));
        if (!events.length)
            list.innerHTML = '<p>No upcoming events are currently scheduled.</p>';
        for (const e of events) {
            const item = document.createElement('div');
            item.style = 'padding:18px 0;border-bottom:1px solid #e7e4dc';
            item.innerHTML = `<div style="font-size:11px;letter-spacing:1.5px;color:#b28c55;font-weight:800">${safe(e.event_date)}</div><h3 style="font:normal 23px Georgia,serif;margin:9px 0">${safe(e.event_title)}</h3><p style="color:#687971">${safe(e.remaining_places)} of ${safe(e.capacity)} places available</p><button type="button" class="btn btn-dark" style="border:0" ${Number(e.remaining_places) <= 0 ? 'disabled' : ''}>Choose event →</button>`;
            item.querySelector('button').addEventListener('click', () => { select.value = e.event_id; el('registration-form').scrollIntoView({ behavior: 'smooth' }); });
            list.appendChild(item);
            const opt = new Option(`${e.event_title} (${e.remaining_places} places)`, String(e.event_id));
            opt.disabled = Number(e.remaining_places) <= 0;
            select.add(opt);
        }
    }
    catch (err) {
        el('event-list').textContent = err.message;
    }
}
el('registration-form').addEventListener('submit', async (e) => { e.preventDefault(); const data = Object.fromEntries(new FormData(e.currentTarget)); const msg = el('registration-message'); msg.textContent = 'Submitting…'; try {
    if (!data.event_id)
        throw Error('Choose an event.');
    await api('/api/public/events/' + encodeURIComponent(data.event_id) + '/register', { method: 'POST', body: JSON.stringify({ name: data.name, email: data.email }) });
    msg.className = 'public-alert success';
    msg.textContent = 'Successfully registered for this event.';
    e.currentTarget.reset();
    await load();
}
catch (err) {
    msg.className = 'public-alert error';
    msg.textContent = err.message;
} });
load();

