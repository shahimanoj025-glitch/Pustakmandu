// PustakMandu frontend: functions below control the page and call Flask APIs.
'use strict';
const $ = id => document.getElementById(id);
const safe = value => String(value ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
let books = [], visibleCount = 8;
let searchRequest = 0, searchDebounce = null;
const palette = ['ink', 'moss', 'clay', 'sand', 'plum', 'ocean'];
const dformat = d => { try {
    return new Date(String(d) + 'T12:00:00').toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' });
}
catch {
    return d;
} };
// bookCard: page helper or user action.
function bookCard(b, i) {
    const c = palette[i % palette.length];
    const n = String(b.title || 'Book').split(/\s+/);
    const title = n.length > 3 ? `${n.slice(0, 3).join(' ')}<br>${n.slice(3).join(' ')}` : safe(b.title);
    const avail = Number(b.available_copies) > 0;
    return `<article class="book-card"><div class="book-cover cover-${c}"><span class="cover-ornament">✳</span><span class="cover-title">${safe(b.title)}</span><span class="cover-author">${safe(b.author)}</span><span class="cover-lines"></span></div><div class="book-meta"><span class="book-category">LIBRARY COLLECTION</span><h3>${safe(b.title)}</h3><p>${safe(b.author)}</p><span class="availability ${avail ? 'yes' : 'no'}"><span class="status-dot"></span>${avail ? `${safe(b.available_copies)} available` : 'Currently on loan'}</span></div></article>`;
}
// renderBooks: page helper or user action.
function renderBooks() {
    const grid = $('book-grid');
    grid.innerHTML = books.length ? books.slice(0, visibleCount).map(bookCard).join('') : '<div class="empty-state">No matching books found. Try another search.</div>';
    $('book-count').textContent = `Showing ${Math.min(visibleCount, books.length)} of ${books.length} books`;
    $('view-more-books').hidden = visibleCount >= books.length;
}
// loadBooks: page helper or user action.
async function loadBooks(query = '') {
    // Ignore late HTTP responses from older searches (e.g. '4' after '44').
    const requestId = ++searchRequest;
    $('book-grid').innerHTML = '<div class="loading">Finding books in the catalogue…</div>';
    try {
        const res = await fetch('/api/public/books?q=' + encodeURIComponent(query));
        if (!res.ok)
            throw Error('Could not load books.');
        const results = await res.json();
        if (requestId !== searchRequest) return;
        books = results;
        visibleCount = 8;
        renderBooks();
        $('book-stat').textContent = books.length + '+';
    }
    catch (e) {
        if (requestId !== searchRequest) return;
        $('book-grid').innerHTML = '<div class="empty-state">Unable to load books. Check the MySQL connection and refresh.</div>';
    }
}
// loadEvents: page helper or user action.
async function loadEvents() {
    try {
        const r = await fetch('/api/public/events');
        if (!r.ok)
            throw Error('Could not load events.');
        const events = await r.json();
        $('event-stat').textContent = events.length;
        $('event-grid').innerHTML = events.length ? events.slice(0, 3).map((event, i) => {
            const date = String(event.event_date || '');
            const parts = date.split('-');
            const day = parts[2] || '—';
            const month = parts[1] ? new Date(date + 'T12:00:00').toLocaleDateString('en-GB', { month: 'short' }) : 'EVT';
            const full = Number(event.remaining_places) <= 0;
            return `<article class="event-card"><div class="event-image event-bg-${i % 3}"><div class="event-number">0${i + 1}</div><div class="event-poster-icon">${['✺', '✳', '✦'][i % 3]}</div><span>PUSTAKMANDU EVENTS</span></div><div class="event-content"><div class="event-date"><strong>${safe(day)}</strong><span>${safe(month).toUpperCase()}</span></div><div><span class="book-category">COMMUNITY & CULTURE</span><h3>${safe(event.event_title)}</h3><p>${safe(event.remaining_places)} places remaining</p><a href="/events/register" class="event-link">${full ? 'View event' : 'Register now'} →</a></div></div></article>`;
        }).join('') : '<div class="empty-state">No upcoming events have been scheduled yet. Please check again soon.</div>';
    }
    catch (e) {
        $('event-grid').innerHTML = '<div class="empty-state">Events are temporarily unavailable.</div>';
    }
}
$('book-search-button').addEventListener('click', () => loadBooks($('book-search').value.trim()));
$('book-search').addEventListener('keydown', e => { if (e.key === 'Enter')
    loadBooks(e.currentTarget.value.trim()); });
$('book-search').addEventListener('input', e => {
    // Search while typing, including numeric book IDs.
    clearTimeout(searchDebounce);
    const query = e.currentTarget.value.trim();
    // Immediately invalidate requests in flight while debounce is pending.
    ++searchRequest;
    searchDebounce = setTimeout(() => loadBooks(query), 200);
});
$('view-more-books').addEventListener('click', () => { visibleCount += 8; renderBooks(); });
$('mobile-menu').addEventListener('click', () => { const nav = $('nav-links'); const open = nav.classList.toggle('open'); $('mobile-menu').setAttribute('aria-expanded', String(open)); });
loadBooks();
loadEvents();

