// PustakMandu frontend: functions below control the page and call Flask APIs.
'use strict';
// Display member IDs using at least five digits.
function formatMemberId(id) {
    if (id === null || id === undefined || id === '') return '—';
    return String(id).padStart(5, '0');
}
/* Presentation layer. Every write uses the Flask REST API; it never accesses SQL directly. */
let csrf = '', user = null, current = 'books', records = [], timer = null, loadNumber = 0, identityGeneration = 0, sessionRequestGeneration = 0;
const $ = id => document.getElementById(id);
const safe = v => String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const today = () => {
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};
const future = () => {
    const d = new Date(); d.setFullYear(d.getFullYear() + 1);
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};
const pill = yes => `<span class="pill ${yes ? '' : 'off'}">${yes ? 'Active' : 'Inactive'}</span>`;
const cell = (text) => `<td>${safe(text)}</td>`;
const BOOK_CATEGORIES = ["Fiction", "Non-fiction", "Science", "Technology", "History", "Biography", "Children", "Education", "Literature", "Reference", "Uncategorised"];
const ROLES = ['Book Administrator', 'Member Administrator', 'Fine Administrator', 'Event Administrator', 'Librarian', 'Library Assistant', 'Circulation Officer', 'Cataloguing Officer', 'Event Coordinator'];

// Local sort options and optional book-specific filters. No schema changes needed.
const SORT_OPTIONS = {
    staff: [['staff_id:desc', 'Newest staff first'], ['staff_id:asc', 'Oldest staff first'], ['full_name:asc', 'Name: A to Z'], ['full_name:desc', 'Name: Z to A'], ['hire_date:desc', 'Recently hired'], ['staff_role:asc', 'Role: A to Z']],
    books: [['book_id:desc', 'Newest books first'], ['book_id:asc', 'Oldest books first'], ['title:asc', 'Title: A to Z'], ['title:desc', 'Title: Z to A'], ['author:asc', 'Author: A to Z'], ['total_copies:desc', 'Most copies'], ['available_copies:desc', 'Most available'], ['catalogued_on:desc', 'Recently catalogued']],
    members: [['member_id:desc', 'Newest members first'], ['member_id:asc', 'Oldest members first'], ['full_name:asc', 'Name: A to Z'], ['full_name:desc', 'Name: Z to A'], ['join_date:desc', 'Recently joined'], ['expiry_date:asc', 'Expiring soon']],
    loans: [['fine_id:desc', 'Newest loans first'], ['fine_id:asc', 'Oldest loans first'], ['borrow_date:desc', 'Recently borrowed'], ['due_date:asc', 'Due date: earliest'], ['fine_amount:desc', 'Highest fines'], ['fine_amount:asc', 'Lowest fines'], ['member_name:asc', 'Member: A to Z']],
    events: [['event_date:asc', 'Event date: soonest'], ['event_date:desc', 'Event date: latest'], ['event_title:asc', 'Event title: A to Z'], ['remaining_places:desc', 'Most free places'], ['event_id:desc', 'Newest events first']]
};
const SORT_NUMERIC_FIELDS = new Set(['staff_id','book_id','member_id','fine_id','event_id','total_copies','available_copies','fine_amount','remaining_places','capacity']);
const SORT_DATE_FIELDS = new Set(['hire_date','catalogued_on','join_date','expiry_date','borrow_date','due_date','event_date']);
// Sorting a copied array preserves record IDs and action lookup in the underlying data.
function sortedRows(rows) {
    const [field, direction] = ($('sort-by').value || '').split(':');
    const factor = direction === 'desc' ? -1 : 1;
    const idField = SCHEMAS[current].id;
    return [...rows].sort((a, b) => {
        const av = a[field], bv = b[field];
        if (av == null && bv != null) return 1;
        if (bv == null && av != null) return -1;
        let comparison = 0;
        if (SORT_NUMERIC_FIELDS.has(field)) comparison = Number(av || 0) - Number(bv || 0);
        else if (SORT_DATE_FIELDS.has(field)) comparison = String(av || '').localeCompare(String(bv || ''));
        else comparison = String(av || '').localeCompare(String(bv || ''), undefined, { sensitivity: 'base', numeric: true });
        return factor * comparison || Number(b[idField]) - Number(a[idField]);
    });
}
function visibleRows() {
    let rows = records;
    if (current === 'books') {
        const category = $('book-category-filter').value;
        const stock = $('book-stock-filter').value;
        if (category) rows = rows.filter(r => r.category === category);
        if (stock === 'in-stock') rows = rows.filter(r => r.is_active && Number(r.available_copies) > 0);
        if (stock === 'out-of-stock') rows = rows.filter(r => r.is_active && Number(r.available_copies) === 0);
    }
    return sortedRows(rows);
}

const SCHEMAS = {
    staff: {
        title: 'Staff Management', help: 'Add, edit, search, filter and manage staff accounts.', path: '/api/staff', id: 'staff_id',
        columns: [['staff_id', 'ID'], ['full_name', 'Full name'], ['email', 'Email'], ['staff_role', 'Role'], ['hire_date', 'Hire date'], ['is_active', 'Status']],
        fields: [['full_name', 'Full name', 'text'], ['email', 'Email address', 'email'], ['staff_role', 'Staff role', 'select', ROLES], ['hire_date', 'Hire date', 'date'], ['password', 'Password (leave blank to keep existing)', 'password']],
        filters: [['', 'All staff'], ['active', 'Active'], ['inactive', 'Inactive']]
    },
    books: {
        title: 'Book Management', help: 'Manage books, archive unused titles and delete books without history.', path: '/api/books', id: 'book_id',
        columns: [['book_id', 'ID'], ['isbn', 'ISBN'], ['title', 'Title'], ['author', 'Author'], ['category', 'Category'], ['total_copies', 'Copies'], ['available_copies', 'Available'], ['catalogued_on', 'Date added'], ['is_active', 'Status']],
        fields: [['isbn', 'ISBN', 'text'], ['title', 'Title', 'text'], ['author', 'Author', 'text'], ['total_copies', 'Total copies', 'number'], ['catalogued_on', 'Catalogued on', 'date'], ['category', 'Category', 'select', BOOK_CATEGORIES]],
        filters: [['', 'All books'], ['available', 'Available'], ['active', 'Active'], ['inactive', 'Inactive']]
    },
    members: {
        title: 'Member Management', help: 'Register, renew, search, filter and manage library members.', path: '/api/members', id: 'member_id',
        columns: [['member_id', 'Member ID'], ['full_name', 'Full name'], ['email', 'Email'], ['join_date', 'Joined'], ['expiry_date', 'Expiry'], ['registered_by_name', 'Registered by'], ['is_active', 'Status']],
        fields: [['full_name', 'Full name', 'text'], ['email', 'Email', 'email'], ['join_date', 'Join date', 'date'], ['expiry_date', 'Expiry date', 'date'], ['password', 'Member login password (10+ characters)', 'password']],
        filters: [['', 'All members'], ['active', 'Active'], ['inactive', 'Inactive'], ['expired', 'Expired'], ['valid', 'Valid membership']]
    },
    loans: {
        title: 'Borrow & Return / Fine', help: 'Issue books, record returns, calculate overdue amounts and review payments.', path: '/api/loans', id: 'fine_id',
        columns: [['fine_id', 'Loan ID'], ['member_id', 'Member ID'], ['member_name', 'Member'], ['book_title', 'Book'], ['borrow_date', 'Borrowed'], ['due_date', 'Due'], ['return_date', 'Returned'], ['fine_amount', 'Fine DKK'], ['fine_status', 'Fine status']],
        fields: [['member_id', 'Member ID', 'number'], ['book_id', 'Book ID', 'number']],
        editFields: [['member_id', 'Member ID', 'number'], ['book_id', 'Book ID', 'number'], ['borrow_date', 'Borrowed', 'date'], ['return_date', 'Returned (leave blank for an open loan)', 'date']],
        filters: [['', 'All borrow records'], ['open', 'Open loans'], ['overdue', 'Overdue'], ['returned', 'Returned'], ['unpaid', 'Unpaid fines'], ['paid', 'Paid fines']]
    },
    events: {
        title: 'Event Management', help: 'Schedule events, manage registrations and capacity.', path: '/api/events', id: 'event_id',
        columns: [['event_id', 'ID'], ['event_title', 'Event'], ['event_date', 'Date'], ['organiser_name', 'Organiser'], ['featured_book', 'Featured book'], ['capacity', 'Capacity'], ['remaining_places', 'Free places'], ['is_active', 'Status']],
        fields: [['event_title', 'Event title', 'text'], ['event_date', 'Event date', 'date'], ['staff_id', 'Event organiser', 'event-staff'], ['book_id', 'Featured book (optional)', 'event-book'], ['capacity', 'Capacity', 'number']],
        filters: [['', 'All events'], ['upcoming', 'Upcoming'], ['completed', 'Completed'], ['active', 'Active'], ['inactive', 'Cancelled']]
    }
};
// api: page helper or user action.
async function api(path, options = {}) {
    const res = await fetch(path, { credentials: 'same-origin', ...options, headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf, ...(options.headers || {}) } });
    let json;
    try {
        json = await res.json();
    }
    catch {
        throw Error(`Server error (${res.status}). Check the Flask terminal for details.`);
    }
    if (!res.ok)
        throw Error(json.error || `Request failed (${res.status})`);
    return json;
}
// notice: page helper or user action.
function notice(msg, error = false) { const box = $('notice'); box.className = 'message ' + (error ? 'error' : 'success'); box.textContent = msg; }
// view: page helper or user action.
function view(logged) { $('shell').hidden = !logged; $('login-screen').hidden = logged; }
// init: page helper or user action.
async function init() {
    // Ignore an old session response if a login/logout started in the meantime.
    const requestId = ++sessionRequestGeneration;
    try {
        const state = await api('/api/session');
        if (requestId !== sessionRequestGeneration) return;
        csrf = state.csrf_token;
        user = state.user;
        ++identityGeneration; ++loadNumber;
        if (!user) { records = []; $('table-body').replaceChildren(); $('user-badge').replaceChildren(); }
        view(Boolean(user));
        if (user)
            afterLogin();
    }
    catch (err) {
        if (requestId !== sessionRequestGeneration) return;
        view(false);
        $('login-msg').textContent = err.message;
    }
}
// afterLogin: page helper or user action.
function afterLogin() {
    const box = $('user-badge');
    box.innerHTML = `${safe(user.name)}<small>${safe(user.role)}</small>`;
    const modules = user.modules || [];
    $('menu').querySelectorAll('button[data-module]').forEach(b => b.hidden = !modules.includes(b.dataset.module));
    if (modules.length)
        switchModule(modules[0]);
    else
        notice('This staff account has no assigned management module.', true);
}
// Validate the cookie again after browser back/forward or returning to this tab.
window.addEventListener('pageshow', e => { if (e.persisted) init(); });
// No focus-triggered session reload: a pending request can overwrite a new login.
$('login-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const loginAttempt = ++sessionRequestGeneration; // Supersede earlier login/session checks.
    const loginForm = e.currentTarget; // Save before await; currentTarget becomes null afterward.
    const form = new FormData(loginForm);
    $('login-msg').textContent = 'Signing in…';
    user = null; records = []; ++loadNumber; ++identityGeneration;
    $('table-body').replaceChildren(); $('user-badge').replaceChildren();
    view(false); // Hide previous staff data while changing accounts.
    try {
        const res = await api('/api/login', { method: 'POST', body: JSON.stringify({ email: form.get('email'), password: form.get('password') }) });
        if (loginAttempt !== sessionRequestGeneration) return;
        csrf = res.csrf_token;
        loginForm.reset();
        $('login-msg').textContent = '';
        // Navigation discards old admin views and reloads identity from the new cookie.
        window.location.replace('/staff');
    }
    catch (err) {
        if (loginAttempt !== sessionRequestGeneration) return;
        $('login-msg').className = 'message error';
        $('login-msg').textContent = err.message;
    }
});
$('logout').addEventListener('click', async () => {
    ++sessionRequestGeneration;
    try {
        const r = await api('/api/logout', { method: 'POST', body: '{}' });
        csrf = r.csrf_token;
        user = null; records = []; ++loadNumber; ++identityGeneration;
        $('table-body').replaceChildren();
        $('user-badge').replaceChildren();
        view(false);
        window.location.replace('/staff/login');
    }
    catch (e) {
        notice(e.message, true);
    }
});
$('menu').addEventListener('click', e => {
    const button = e.target.closest('button[data-module]');
    if (button)
        switchModule(button.dataset.module);
});
// switchModule: page helper or user action.
function switchModule(module) {
    if (!user || !(user.modules || []).includes(module))
        return;
    current = module;
    const cfg = SCHEMAS[module];
    $('section-title').textContent = cfg.title;
    $('section-help').textContent = cfg.help;
    $('menu').querySelectorAll('button').forEach(b => b.classList.toggle('active', b.dataset.module === module));
    $('search').value = '';
    $('search').placeholder = `Search ${module === 'loans' ? 'Loan ID (exact), member name, book, or YYYY-MM-DD date' : module === 'events' ? 'event title' : 'records'}…`;
    $('filter').replaceChildren(...cfg.filters.map(([v, label]) => new Option(label, v)));
    // Reset sort and book-only filters when changing workspaces.
    $('sort-by').replaceChildren(...SORT_OPTIONS[module].map(([v, label]) => new Option(label, v)));
    $('book-extra-filters').hidden = module !== 'books';
    $('book-category-filter').replaceChildren(new Option('All categories', ''), ...BOOK_CATEGORIES.map(c => new Option(c, c)));
    $('book-stock-filter').value = '';
    $('role-filter').hidden = module !== 'staff';
    $('date-filters').hidden = module !== 'loans';
    $('role-filter').replaceChildren(new Option('All roles', ''), ...ROLES.map(r => new Option(r, r)));
    $('add').textContent = module === 'loans' ? '+ Issue book' : '+ Add new';

    $('notice').textContent = '';
    load();
}
// load: page helper or user action.
async function load() {
    const cfg = SCHEMAS[current];
    const thisLoad = ++loadNumber;
    const requestedModule = current;
    const requestedIdentity = identityGeneration;
    // Clear the previous module's columns and rows immediately.
    $('table-head').innerHTML = `<tr>${cfg.columns.map(([, label]) => `<th>${safe(label)}</th>`).join('')}<th>Actions</th></tr>`;
    $('table-body').innerHTML = `<tr><td colspan="${cfg.columns.length + 1}" class="empty">Loading records…</td></tr>`;
    $('table-summary').textContent = '';
    records = [];
    try {
        const p = new URLSearchParams({ q: $('search').value, status: $('filter').value });
        if (current === 'staff') p.set('role', $('role-filter').value);
        if (current === 'loans') {
            if ($('date-from').value) p.set('from', $('date-from').value);
            if ($('date-to').value) p.set('to', $('date-to').value);
        }
        const result = await api(cfg.path + '?' + p.toString());
        if (thisLoad !== loadNumber || current !== requestedModule || requestedIdentity !== identityGeneration || !user) return;
        records = result;
        renderTable();
    }
    catch (err) {
        if (thisLoad !== loadNumber || current !== requestedModule || requestedIdentity !== identityGeneration || !user) return;
        $('table-body').innerHTML = `<tr><td colspan="${cfg.columns.length + 1}" class="empty">${safe(err.message)}</td></tr>`;
        notice(err.message, true);
    }
}
// renderTable: page helper or user action.
function renderTable() {
    const cfg = SCHEMAS[current];
    $('table-head').innerHTML = `<tr>${cfg.columns.map(([, label]) => `<th>${safe(label)}</th>`).join('')}<th>Actions</th></tr>`;
    const shown = visibleRows();
    $('table-body').innerHTML = shown.length ? shown.map(row => renderRow(row, cfg)).join('') : `<tr><td colspan="${cfg.columns.length + 1}" class="empty">No records found.</td></tr>`;
    const countText = shown.length === records.length ? `Showing ${shown.length} record(s).` : `Showing ${shown.length} of ${records.length} matching record(s).`;
    $('table-summary').textContent = `${countText} ${current === 'loans' ? 'Fine: 5 DKK/day after 14 days.' : ''}`;
}
// renderRow: page helper or user action.
function renderRow(row, cfg) {
    const id = row[cfg.id];
    const tds = cfg.columns.map(([key]) => key === 'is_active' ? `<td>${pill(row[key])}</td>` : cell(key === 'member_id' ? formatMemberId(row[key]) : row[key] ?? '—')).join('');
    let actions = '';
    if (current === 'loans') {
        actions += `<button class="secondary mini" data-action="loan-details" data-id="${id}">View</button>`;
        if (row.fine_status === 'Paid')
            actions += `<button class="secondary mini" data-action="payment-details" data-id="${id}">Payment details</button>`;
        // Every loan has an Edit control, even if the fine has been paid.
        actions += `<button class="secondary mini" data-action="edit" data-id="${id}">Edit</button>`;
        if (!row.is_returned)
            actions += `<button class="secondary mini" data-action="return" data-id="${id}">Return</button>`;
        // Payment control always appears, but cannot be used with no payable fine.
        const payable = row.is_returned && row.fine_status === 'Unpaid' && Number(row.fine_amount) > 0;
        actions += `<button class="secondary mini" data-action="pay" data-id="${id}" ${payable ? '' : 'disabled title="No unpaid returned fine"'}>Pay fine</button>`;
        // Only returned records without fines can be considered for deletion.
        // The backend also checks payment and edit history before deleting.
        const deletable = row.is_returned && row.fine_status === 'No fine' && Number(row.fine_amount) === 0;
        actions += `<button class="danger mini" data-action="delete-loan" data-id="${id}" ${deletable ? '' : 'disabled title="Only returned records with no fine can be deleted"'}>Delete</button>`;
    }
    else {
        if (current === 'members') actions += `<button class="secondary mini" data-action="member-view" data-id="${id}">View</button>`;
        actions += `<button class="secondary mini" data-action="edit" data-id="${id}">Edit</button>`;
        if (row.is_active)
            actions += `<button class="danger mini" data-action="deactivate" data-id="${id}">${current === 'events' ? 'Cancel' : current === 'books' ? 'Archive' : 'Deactivate'}</button>`;
        else
            actions += `<button class="secondary mini" data-action="activate" data-id="${id}">Activate</button>`;
        // A separate permanent-delete action is available for non-admin staff.
        if (current === 'staff' && row.staff_role !== 'Library Administrator')
            actions += `<button class="danger mini" data-action="delete-staff" data-id="${id}">Delete</button>`;
        if (current === 'books')
            actions += `<button class="danger mini" data-action="delete-book" data-id="${id}">Delete</button>`;
        if (current === 'members')
            actions += `<button class="danger mini" data-action="delete-member" data-id="${id}">Remove</button>`;
        if (current === 'events') {
            actions += `<button class="secondary mini" data-action="regs" data-id="${id}">Registrations</button>`;
            // Permanent deletion is only allowed for events without registrations.
            actions += `<button class="danger mini" data-action="delete-event" data-id="${id}">Delete</button>`;
        }
        if (current === 'members' && row.is_active)
            actions += `<button class="secondary mini" data-action="credentials" data-id="${id}">Member login</button>`;
    }
    return `<tr>${tds}<td class="actions">${actions}</td></tr>`;
}
$('refresh').addEventListener('click', load);
$('filter').addEventListener('change', load);
// These controls operate on the current API results, so they are immediate.
$('sort-by').addEventListener('change', renderTable);
$('book-category-filter').addEventListener('change', renderTable);
$('book-stock-filter').addEventListener('change', renderTable);
$('role-filter').addEventListener('change', load);
$('date-from').addEventListener('change', load);
$('date-to').addEventListener('change', load);
$('search').addEventListener('input', () => {
    // Invalidate an old response as soon as the search text changes.
    ++loadNumber; clearTimeout(timer); timer = setTimeout(load, 180);
});
$('add').addEventListener('click', () => openEditor(null));
$('table-body').addEventListener('click', async (e) => {
    const b = e.target.closest('button[data-action]');
    if (!b)
        return;
    const action = b.dataset.action, id = Number(b.dataset.id), cfg = SCHEMAS[current];
    const row = records.find(r => r[cfg.id] === id);
    if (!row)
        return;
    if (action === 'edit') {
        openEditor(row);
        return;
    }
    if (action === 'member-view') {
        showMemberDetails(row);
        return;
    }
    if (action === 'loan-details') {
        await showLoanDetails(row);
        return;
    }
    if (action === 'payment-details') {
        await showPaymentDetails(row);
        return;
    }
    if (action === 'credentials') {
        window.pendingMemberId = id;
        $('member-password-input').value = '';
        $('credentials-msg').textContent = '';
        $('member-credentials').showModal();
        return;
    }
    if (action === 'regs') {
        showRegistrations(id, row.event_title);
        return;
    }
    const labels = { deactivate: current === 'books' ? 'Archive this book? It will remain in history.' : 'Deactivate/cancel this record?', activate: 'Reactivate this record?', return: 'Record this book as returned?', pay: 'Mark this fine as paid?', 'delete-book': 'Permanently delete this book? This is only allowed when it has no borrowing or event history.', 'delete-member': 'Remove this member? Members with borrowing or event history will be deactivated instead.', 'delete-staff': 'Permanently delete this staff member? Only staff with no linked member, event or audit records can be deleted. This cannot be undone.', 'delete-event': 'Permanently delete this event? Only events with no registrations (including cancelled registrations) can be deleted. This cannot be undone.', 'delete-loan': 'Permanently delete this returned borrowing record? Only records without fines, payment receipts or edit history can be deleted. This cannot be undone.' };
    if (!confirm(labels[action] || 'Continue?'))
        return;
    let path = cfg.path + '/' + id, method = 'POST';
    if (action === 'deactivate')
        method = 'DELETE';
    else if (action === 'delete-staff') {
        method = 'DELETE';
        path += '/permanent';
    }
    else if (action === 'delete-book') {
        method = 'DELETE';
        path += '/permanent';
    }
    else if (action === 'delete-member') {
        method = 'DELETE';
        path += '/permanent';
    }
    else if (action === 'delete-event') {
        method = 'DELETE';
        path += '/permanent';
    }
    else if (action === 'delete-loan') {
        method = 'DELETE';
        path += '/permanent';
    }
    else if (action === 'activate')
        path += '/activate';
    else if (action === 'return')
        path += '/return';
    else if (action === 'pay')
        path += '/pay';
    try {
        const data = await api(path, { method, body: method === 'POST' ? '{}' : undefined });
        notice(data.message);
        await load();
    }
    catch (err) {
        notice(err.message, true);
    }
});
// openEditor: page helper or user action.
async function openEditor(row) {
    const cfg = SCHEMAS[current];
    const editing = Boolean(row);

    // Clear, consistent form titles across all management modules.
    const formTitles = {
        staff:   ['Add Staff', 'Edit Staff'],
        books:   ['Add Book', 'Edit Book'],
        members: ['Add Member', 'Edit Member'],
        loans:   ['Issue Book', 'Edit Borrowing Record'],
        events:  ['Add Event', 'Edit Event']
    };

    $('editor-title').textContent =
        formTitles[current][editing ? 1 : 0];

    const container = $('editor-fields');
    container.innerHTML = '';
    $('editor-message').textContent = '';
    $('editor-message').className = 'message';
    $('editor-form').classList.remove('show-errors');
    (current === 'loans' && editing ? cfg.editFields : cfg.fields).forEach(([name, label, type, options]) => {
        const wrap = document.createElement('label');
        if (type === 'password')
            wrap.className = 'full';
        wrap.append(document.createTextNode(label));
        let field;
        if (type === 'select' || type === 'event-staff' || type === 'event-book') {
            field = document.createElement('select');
            // No silent default choice: a missing category/role must turn red on submit.
            field.append(new Option('Select ' + label.toLowerCase() + '…', ''));
            if (type === 'select') options.forEach(value => field.append(new Option(value, value)));
            // Event organiser/book lists are loaded from the shared database below.
        }
        else {
            field = document.createElement('input');
            field.type = type;
            if (type === 'number') {
                field.min = '1';
                field.step = '1';
            }
            if (name === 'isbn') {
                field.maxLength = 13;
                field.pattern = '(?:[0-9]{13}|[0-9]{9}[0-9Xx])';
                field.title = 'Enter a 13-digit ISBN or a 10-character ISBN (last character may be X).';
                field.inputMode = 'numeric';
            }
            if (['full_name', 'author'].includes(name)) {
                // Use the shared JavaScript validator below instead of an HTML
                // pattern: modern browsers parse HTML patterns in Unicode "v"
                // mode, where an unescaped hyphen can invalidate the pattern.
                field.title = 'Use letters, spaces, periods, hyphens and apostrophes only.';
            }
            if (name === 'catalogued_on' || name === 'hire_date' || name === 'borrow_date' || name === 'return_date') field.max = today();
            if (name === 'event_date' || name === 'expiry_date') field.min = today();
            if (name === 'join_date' && !editing) field.min = today();
            if (type === 'password')
                field.autocomplete = 'new-password';
        }
        field.name = name;
        let v = editing ? row[name] : '';
        if (!editing && name === 'hire_date')
            v = today();
        if (!editing && name === 'catalogued_on')
            v = today();
        if (!editing && name === 'join_date')
            v = today();
        if (!editing && name === 'expiry_date')
            v = future();
        if (!editing && name === 'event_date')
            v = today();
        if (!editing && name === 'staff_id')
            v = user.id;
        if (!editing && name === 'capacity')
            v = 20;
        if (!editing && name === 'total_copies')
            v = 1;
        if (v !== null && v !== undefined && type !== 'password')
            field.value = v;
        if (name === 'join_date' && editing) {
            // Existing members may have historical join dates; the backend prevents changing them to another past date.
            field.title = 'Do not backdate an existing membership.';
        }
        if (name === 'password') {
            field.placeholder = editing ? 'Optional: change password' : '10+ characters';
            field.minLength = 10;
            field.maxLength = 256;
        }
        if (name === 'book_id' && current === 'events')
            field.title = 'A featured book is optional.';
        else if (type === 'number')
            field.placeholder = 'Enter ' + label.toLowerCase();
        if (current === 'events' && name === 'event_title') {
            field.minLength = 3; field.maxLength = 100;
        }
        field.required = !(editing && name === 'password') && !(current === 'events' && name === 'book_id') && !(current === 'loans' && editing && name === 'return_date');
        wrap.appendChild(field);
        // Reserve a readable, accessible error message under every field.
        const hint = document.createElement('small');
        hint.className = 'field-feedback';
        hint.id = 'error-' + name;
        hint.hidden = true;
        field.setAttribute('aria-describedby', hint.id);
        wrap.appendChild(hint);
        container.appendChild(wrap);
    });
    $('editor-form').dataset.editId = editing ? String(row[cfg.id]) : '';
    $('editor').showModal();
    container.querySelector('input,select')?.focus();
    if (current === 'events') {
        // This endpoint checks the event role and returns names, not passwords.
        // Keep the real foreign-key IDs as select values.
        try {
            const options = await api('/api/events/options');
            if (!$('editor').open || current !== 'events') return;
            for (const [name, choices, placeholder] of [
                ['staff_id', options.staff, 'Select an active organiser…'],
                ['book_id', options.books, 'No featured book']
            ]) {
                const field = container.querySelector(`[name="${name}"]`);
                if (!field) continue;
                const selected = editing ? String(row[name] ?? '') : name === 'staff_id' ? String(user.id) : '';
                field.replaceChildren(new Option(placeholder, ''));
                choices.forEach(item => field.add(new Option(item.name, String(item.id))));
                // Existing historical values may be inactive. Preserve on Edit.
                if (selected && ![...field.options].some(item => item.value === selected)) {
                    field.add(new Option(`Previously assigned ID ${selected}`, selected));
                }
                field.value = selected;
            }
        } catch (error) {
            $('editor-message').className = 'message error';
            $('editor-message').textContent = 'Could not load event choices: ' + error.message;
        }
    }
}
$('close-editor').addEventListener('click', () => $('editor').close());
$('cancel-editor').addEventListener('click', () => $('editor').close());
// Match the server's person_name rule for staff, members and book authors.
// A direct Unicode regex avoids HTML pattern incompatibilities across browsers.
const PERSON_NAME_PATTERN = /^[\p{L} .'-]+$/u;

// Check EVERY control in one pass. Native validation popups are disabled on
// this dialog because they stop at the first invalid field.
function validateEditor(form, { focus = true } = {}) {
    const fields = [...form.querySelectorAll('input,select')];
    const invalid = new Map();
    fields.forEach(field => {
        if (!field.checkValidity()) {
            const validity = field.validity;
            const reason = validity.valueMissing ? 'This field is required.'
                : validity.typeMismatch ? 'Enter a valid email address.'
                : validity.patternMismatch ? (field.title || 'Use the required format.')
                : validity.rangeUnderflow ? `Minimum value: ${field.min}.`
                : validity.rangeOverflow ? `Maximum value: ${field.max}.`
                : validity.tooShort ? `Use at least ${field.minLength} characters.`
                : validity.tooLong ? `Use at most ${field.maxLength} characters.`
                : validity.stepMismatch ? 'Enter a whole number.'
                : 'Check this value.';
            invalid.set(field, reason);
        }
    });
    // Cross-field/domain rules are checked for every control, regardless of
    // whether another control has already failed native validation.
    fields.forEach(field => {
        const value = field.value.trim();
        if (!value || invalid.has(field)) return;
        if (['full_name', 'author'].includes(field.name) &&
            (!PERSON_NAME_PATTERN.test(value) || !/[\p{L}]/u.test(value))) {
            invalid.set(field, 'Use letters, spaces, periods, hyphens and apostrophes only (no numbers).');
        }
        if (field.name === 'event_title' && value.length < 3) {
            invalid.set(field, 'Event title must contain at least 3 characters.');
        }
        // HTML maxlength limits normally prevent typing too much, but validate
        // programmatic/pasted data against the application layer as well.
        const maxLength = { full_name: 160, author: 160, title: 200,
            event_title: 100, email: 254 }[field.name];
        if (maxLength && value.length > maxLength)
            invalid.set(field, `Use at most ${maxLength} characters.`);
    });
    // Validate related dates together, rather than stopping at the first field.
    const borrowed = form.elements.namedItem('borrow_date');
    const returned = form.elements.namedItem('return_date');
    if (borrowed?.value && returned?.value && returned.value < borrowed.value) {
        invalid.set(borrowed, 'Borrow date must be on or before return date.');
        invalid.set(returned, 'Return date cannot precede borrowing.');
    }
    const joined = form.elements.namedItem('join_date');
    const expiry = form.elements.namedItem('expiry_date');
    if (joined?.value && expiry?.value && expiry.value < joined.value) {
        invalid.set(joined, 'Join date must not be after expiry date.');
        invalid.set(expiry, 'Expiry date must be on or after join date.');
    }
    // Backend and frontend agree that a staff/member password needs 10 characters.
    fields.forEach(field => {
        const error = invalid.get(field);
        field.classList.toggle('field-error', Boolean(error));
        field.setAttribute('aria-invalid', error ? 'true' : 'false');
        const hint = document.getElementById('error-' + field.name);
        if (hint) { hint.hidden = !error; hint.textContent = error || ''; }
    });
    form.classList.toggle('show-errors', invalid.size > 0);
    const noticeBox = $('editor-message');
    noticeBox.className = invalid.size ? 'message error' : 'message';
    noticeBox.textContent = invalid.size
        ? `Please correct ${invalid.size} highlighted field${invalid.size === 1 ? '' : 's'} before saving.`
        : '';
    if (invalid.size && focus) invalid.keys().next().value.focus();
    return invalid.size === 0;
}
$('editor-form').noValidate = true;
$('editor-form').addEventListener('input', () => {
    if ($('editor-form').classList.contains('show-errors')) validateEditor($('editor-form'), { focus: false });
});
$('editor-form').addEventListener('change', () => {
    if ($('editor-form').classList.contains('show-errors')) validateEditor($('editor-form'), { focus: false });
});
$('editor-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    if (!validateEditor(e.currentTarget)) return;
    const cfg = SCHEMAS[current];
    const editId = e.currentTarget.dataset.editId;
    const data = Object.fromEntries(new FormData(e.currentTarget));
    if (data.password === '')
        delete data.password;
    if (data.book_id === '')
        data.book_id = null;
    const url = cfg.path + (editId ? '/' + editId : '');
    try {
        const result = await api(url, { method: editId ? 'PUT' : 'POST', body: JSON.stringify(data) });
        $('editor').close();
        notice(result.message || 'Saved.');
        await load();
    }
    catch (err) {
        const box = $('editor-message');
        box.className = 'message error';
        box.textContent = err.message;
    }
});
$('close-details').addEventListener('click', () => $('details').close());

// Paid fines remain visible as historical records; no destructive actions are offered.
async function showLoanDetails(row) {
    // The current payment history is retrieved from the server, never inferred from the status label.
    try {
        const details = await api('/api/loans/' + row.fine_id + '/details');
        row = { ...row, payment: details.payment };
    } catch (error) { notice(error.message, true); return; }
    $('details-title').textContent = `Borrowing record #${row.fine_id}`;
    const fields = [
        ['Member ID', formatMemberId(row.member_id)], ['Member', row.member_name],
        ['Book', row.book_title], ['Borrowed', row.borrow_date],
        ['Due date (borrowed + 14 days)', row.due_date], ['Returned', row.return_date || 'Not yet returned'],
        ['Fine calculation period', `${row.due_date} to ${row.return_date || today()}`],
        ['Fine rate', '5 DKK per overdue day'],
        ['Days overdue', row.days_overdue], ['Fine (DKK)', row.fine_amount],
        ['Fine status', row.fine_status],
        ['Payment amount (DKK)', row.payment?.amount_paid ?? 'Not recorded'],
        ['Paid at', row.payment?.paid_at ?? 'Not recorded'],
        ['Recorded by', row.payment?.recorded_by ?? 'Not recorded']
    ];
    $('details-content').innerHTML = `<dl class="record-details">${fields.map(([name, value]) =>
        `<div><dt>${safe(name)}</dt><dd>${safe(value ?? '—')}</dd></div>`).join('')}</dl>`;
    $('details').showModal();
}
// Payment details are sourced from the receipt table, never fabricated from fine status.
async function showPaymentDetails(row) {
    try {
        const result = await api(`/api/loans/${row.fine_id}/details`);
        const payment = result.payment;
        $('details-title').textContent = `Fine payment details · Loan #${row.fine_id}`;
        const fields = [
            ['Loan ID', row.fine_id], ['Member', row.member_name], ['Book', row.book_title],
            ['Fine amount (DKK)', row.fine_amount], ['Fine status', row.fine_status],
            ['Amount Paid', payment?.amount_paid != null
                ? `${payment.amount_paid} DKK`
                : 'Not recorded'],

            ['Paid Date', payment?.paid_at
                ? new Date(payment.paid_at).toLocaleString('en-GB')
                : 'Not recorded']
        ];
        $('details-content').innerHTML = `<dl class="record-details">${fields.map(([label, value]) =>
            `<div><dt>${safe(label)}</dt><dd>${safe(value)}</dd></div>`).join('')}</dl>`;
        $('details').showModal();
    } catch (error) { notice(error.message, true); }
}
// Member View intentionally excludes password hashes and other sensitive data.
function showMemberDetails(row) {
    $('details-title').textContent = `Member #${formatMemberId(row.member_id)}`;
    const fields = [['Name', row.full_name], ['Email', row.email],
        ['Join date', row.join_date], ['Membership expiry', row.expiry_date],
        ['Registered by', row.registered_by_name], ['Status', row.is_active ? 'Active' : 'Inactive']];
    $('details-content').innerHTML = `<dl class="record-details">${fields.map(([k,v]) =>
        `<div><dt>${safe(k)}</dt><dd>${safe(v)}</dd></div>`).join('')}</dl>`;
    $('details').showModal();
}
// showRegistrations: page helper or user action.
async function showRegistrations(eventId, title) {
    $('details-title').textContent = 'Registrations · ' + title;
    const container = $('details-content');
    container.textContent = 'Loading…';
    if (!$('details').open)
        $('details').showModal();
    try {
        const rows = await api(`/api/events/${eventId}/registrations`);
        container.innerHTML = rows.length ? `<div class="table-scroll"><table><thead><tr><th>ID</th><th>Participant</th><th>Email</th><th>Type</th><th>Status</th><th>Action</th></tr></thead><tbody>${rows.map(r => `<tr>${cell(r.registration_id)}${cell(r.member_name || r.visitor_name)}${cell(r.member_email || r.visitor_email)}${cell(r.member_id ? 'Member' : 'Visitor')}${cell(r.is_cancelled ? 'Cancelled' : 'Active')}<td>${r.is_cancelled ? '—' : `<button class="danger mini" data-cancel="${r.registration_id}">Cancel</button>`}</td></tr>`).join('')}</tbody></table></div>` : 'No registrations yet.';
        container.onclick = async (e) => {
            const b = e.target.closest('[data-cancel]');
            if (!b || !confirm('Cancel this registration?'))
                return;
            try {
                await api('/api/registrations/' + b.dataset.cancel + '/cancel', { method: 'POST', body: '{}' });
                await showRegistrations(eventId, title);
                await load();
            }
            catch (err) {
                notice(err.message, true);
            }
        };
    }
    catch (err) {
        container.textContent = err.message;
    }
}
init();
// Member Management staff can issue credentials without changing the Member table schema.
$('close-member-credentials').addEventListener('click', () => $('member-credentials').close());
$('member-credentials-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const p = $('member-password-input').value;
    try {
        const result = await api('/api/members/' + window.pendingMemberId + '/credentials', { method: 'POST', body: JSON.stringify({ password: p }) });
        $('member-credentials').close();
        notice(result.message);
    }
    catch (err) {
        $('credentials-msg').className = 'message error';
        $('credentials-msg').textContent = err.message;
    }
});

