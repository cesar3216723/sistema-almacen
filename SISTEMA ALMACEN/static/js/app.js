// Utilidades
document.getElementById('current-date').innerText = new Date().toLocaleDateString('es-ES', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' });

function openModal(modalId) {
    document.getElementById('modal-backdrop').classList.remove('hidden');
    document.getElementById(modalId).classList.remove('hidden');
    document.body.classList.add('modal-open');
}

function closeModal(modalId) {
    document.getElementById('modal-backdrop').classList.add('hidden');
    document.getElementById(modalId).classList.add('hidden');
    document.body.classList.remove('modal-open');
}

// Navegación
const views = ['dashboard', 'inventario', 'herramientas', 'epp', 'quimicos'];
const titles = {
    'dashboard': 'Panel de Control',
    'inventario': 'Inventario General',
    'herramientas': 'Control de Herramientas',
    'epp': 'Gestión de EPP',
    'quimicos': 'Química y Seguridad'
};

function switchView(viewName) {
    views.forEach(v => {
        document.getElementById(`view-${v}`).classList.add('hidden-view');
        document.getElementById(`nav-${v}`).classList.remove('active');
    });
    document.getElementById(`view-${viewName}`).classList.remove('hidden-view');
    document.getElementById(`nav-${viewName}`).classList.add('active');
    document.getElementById('topbar-title').innerText = titles[viewName];

    // Cargar datos según la vista
    if (viewName === 'dashboard') loadDashboard();
    if (viewName === 'inventario') loadInventario();
    if (viewName === 'herramientas') loadHerramientas();
    if (viewName === 'epp') loadEpp();
    if (viewName === 'quimicos') loadQuimicos();
}

// ======================= DASHBOARD =======================
// Store chart instances to destroy before re-creating
let chartInstances = {};

function destroyCharts() {
    Object.values(chartInstances).forEach(c => { if (c) c.destroy(); });
    chartInstances = {};
}

const PALETTE = ['#3b82f6', '#f59e0b', '#ef4444', '#10b981', '#8b5cf6', '#ec4899', '#06b6d4', '#f97316'];

async function loadDashboard() {
    // KPIs
    try {
        const res = await fetch('/api/dashboard/stats');
        const data = await res.json();
        document.getElementById('kpi-inventario').innerText = data.total_inventario;
        document.getElementById('kpi-alertas').innerText = data.alertas_stock;
        document.getElementById('kpi-prestadas').innerText = data.herramientas_prestadas;
        document.getElementById('kpi-quimicos').innerText = data.quimicos_caducar;
    } catch (e) {
        console.error("Error cargando dashboard stats");
    }

    // Charts
    try {
        destroyCharts();
        const res = await fetch('/api/dashboard/charts');
        const cd = await res.json();

        // 1. Bar: Stock Actual vs Mínimo
        chartInstances.stockBar = new Chart(document.getElementById('chart-stock-bar'), {
            type: 'bar',
            data: {
                labels: cd.inventario_bar.labels,
                datasets: [
                    { label: 'Stock Actual', data: cd.inventario_bar.actual, backgroundColor: '#3b82f6', borderRadius: 6 },
                    { label: 'Stock Mínimo', data: cd.inventario_bar.minimo, backgroundColor: '#f87171', borderRadius: 6 }
                ]
            },
            options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'top' } }, scales: { y: { beginAtZero: true } } }
        });

        // 2. Pie: Categorías Inventario
        chartInstances.catPie = new Chart(document.getElementById('chart-cat-pie'), {
            type: 'doughnut',
            data: {
                labels: cd.inventario_pie.labels,
                datasets: [{ data: cd.inventario_pie.values, backgroundColor: PALETTE.slice(0, cd.inventario_pie.labels.length), hoverOffset: 8, borderWidth: 2 }]
            },
            options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'right' } } }
        });

        // 3. Pie: Herramientas Estado
        chartInstances.herrPie = new Chart(document.getElementById('chart-herr-pie'), {
            type: 'doughnut',
            data: {
                labels: cd.herramientas_pie.labels,
                datasets: [{ data: cd.herramientas_pie.values, backgroundColor: ['#10b981', '#f59e0b', '#ef4444'], hoverOffset: 8, borderWidth: 2 }]
            },
            options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'right' } } }
        });

        // 4. Pie: Riesgo Químicos
        chartInstances.quimPie = new Chart(document.getElementById('chart-quim-pie'), {
            type: 'doughnut',
            data: {
                labels: cd.quimicos_pie.labels,
                datasets: [{ data: cd.quimicos_pie.values, backgroundColor: ['#ef4444', '#f59e0b', '#8b5cf6', '#06b6d4'], hoverOffset: 8, borderWidth: 2 }]
            },
            options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'right' } } }
        });

        // 5. Bar horizontal: EPP por Tipo
        chartInstances.eppBar = new Chart(document.getElementById('chart-epp-bar'), {
            type: 'bar',
            data: {
                labels: cd.epp_bar.labels,
                datasets: [{ label: 'Entregas', data: cd.epp_bar.values, backgroundColor: PALETTE.slice(0, cd.epp_bar.labels.length), borderRadius: 6 }]
            },
            options: { indexAxis: 'y', responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { beginAtZero: true, ticks: { stepSize: 1 } } } }
        });

    } catch (e) {
        console.error("Error cargando charts:", e);
    }
}

// ======================= INVENTARIO =======================
async function loadInventario() {
    try {
        const res = await fetch('/api/inventario');
        const data = await res.json();
        const tbody = document.getElementById('tb-inventario');
        tbody.innerHTML = '';
        data.forEach(item => {
            const isLow = item.cantidad_actual <= item.stock_minimo;
            const stockColor = isLow ? 'text-red-600 font-bold' : 'text-slate-800';
            const tr = document.createElement('tr');
            if (isLow) tr.classList.add('bg-red-50'); // Alerta visual en la fila

            tr.innerHTML = `
                <td class="whitespace-nowrap py-4 pl-4 pr-3 text-sm font-medium text-gray-900">${item.sku}</td>
                <td class="whitespace-nowrap px-3 py-4 text-sm text-gray-500">${item.descripcion}</td>
                <td class="whitespace-nowrap px-3 py-4 text-sm text-gray-500"><span class="badge badge-blue">${item.categoria || '-'}</span></td>
                <td class="whitespace-nowrap px-3 py-4 text-sm text-center ${stockColor}">${item.cantidad_actual} <span class="text-xs text-gray-400 ml-1">(Min: ${item.stock_minimo})</span></td>
                <td class="whitespace-nowrap px-3 py-4 text-sm text-center space-x-2">
                    <button onclick="openStockModal(${item.id})" class="text-blue-600 hover:text-blue-900 bg-blue-100 p-1 rounded"><i class="fa-solid fa-plus-minus"></i> Stock</button>
                    <button onclick="deleteItem('inventario', ${item.id})" class="text-red-600 hover:text-red-900 bg-red-100 p-1 rounded"><i class="fa-solid fa-trash"></i></button>
                </td>
            `;
            tbody.appendChild(tr);
        });
    } catch (e) { console.error(e); }
}

async function submitInventario(e) {
    e.preventDefault();
    const payload = {
        sku: document.getElementById('inv-sku').value,
        descripcion: document.getElementById('inv-desc').value,
        categoria: document.getElementById('inv-cat').value,
        proveedor: document.getElementById('inv-prov').value,
        cantidad_actual: parseInt(document.getElementById('inv-cant').value),
        stock_minimo: parseInt(document.getElementById('inv-min').value)
    };
    await req('/api/inventario', 'POST', payload);
    closeModal('modal-inventario');
    document.getElementById('form-inventario').reset();
    loadInventario();
}

function openStockModal(id) {
    document.getElementById('stock-id').value = id;
    document.getElementById('stock-cant').value = '';
    openModal('modal-stock');
}

async function submitStock(e) {
    e.preventDefault();
    const id = document.getElementById('stock-id').value;
    const payload = {
        operacion: document.getElementById('stock-op').value,
        cantidad: parseInt(document.getElementById('stock-cant').value)
    };
    await req(`/api/inventario/${id}`, 'PUT', payload);
    closeModal('modal-stock');
    loadInventario();
}

// ======================= HERRAMIENTAS =======================
async function loadHerramientas() {
    try {
        const res = await fetch('/api/herramientas');
        const data = await res.json();
        const tbody = document.getElementById('tb-herramientas');
        tbody.innerHTML = '';
        data.forEach(item => {
            const isPrestada = item.estatus === 'Prestada';
            const badgeStatus = isPrestada ? 'badge-yellow' : 'badge-green';

            // Botones condicionales
            let checkBtn = isPrestada
                ? `<button onclick="checkIn(${item.id})" class="text-green-700 bg-green-100 hover:bg-green-200 px-2 py-1 rounded text-xs font-bold"><i class="fa-solid fa-arrow-right-to-bracket"></i> Check-in</button>`
                : `<button onclick="openCheckoutModal(${item.id})" class="text-yellow-700 bg-yellow-100 hover:bg-yellow-200 px-2 py-1 rounded text-xs font-bold"><i class="fa-solid fa-arrow-right-from-bracket"></i> Check-out</button>`;

            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td class="whitespace-nowrap py-4 pl-4 pr-3 text-sm font-medium text-gray-900">${item.nombre}</td>
                <td class="whitespace-nowrap px-3 py-4 text-sm text-gray-500">${item.estado}</td>
                <td class="whitespace-nowrap px-3 py-4 text-sm"><span class="badge ${badgeStatus}">${item.estatus}</span></td>
                <td class="whitespace-nowrap px-3 py-4 text-sm text-gray-500">${item.asignada_a || '<span class="text-gray-300">N/A</span>'}</td>
                <td class="whitespace-nowrap px-3 py-4 text-sm text-center text-gray-500 text-xs">
                    ${isPrestada ? `E: ${item.fecha_entrega}<br>D: ${item.fecha_devolucion}` : '-'}
                </td>
                <td class="whitespace-nowrap px-3 py-4 text-sm text-right space-x-2">
                    ${checkBtn}
                    <button onclick="deleteItem('herramientas', ${item.id})" class="text-red-600 hover:text-red-900 bg-red-50 p-1 rounded ml-2"><i class="fa-solid fa-trash"></i></button>
                </td>
            `;
            tbody.appendChild(tr);
        });
    } catch (e) { console.error(e); }
}

async function submitHerramienta(e) {
    e.preventDefault();
    const payload = {
        nombre: document.getElementById('herr-nom').value,
        estado: document.getElementById('herr-est').value
    };
    await req('/api/herramientas', 'POST', payload);
    closeModal('modal-herramienta');
    document.getElementById('form-herramienta').reset();
    loadHerramientas();
}

function openCheckoutModal(id) {
    document.getElementById('check-id').value = id;
    document.getElementById('check-emp').value = '';
    // prefill date today
    document.getElementById('check-dev').value = new Date().toISOString().split('T')[0];
    openModal('modal-checkout');
}

async function submitCheckout(e) {
    e.preventDefault();
    const id = document.getElementById('check-id').value;
    const today = new Date().toISOString().split('T')[0];
    const payload = {
        action: 'checkout',
        asignada_a: document.getElementById('check-emp').value,
        fecha_entrega: today,
        fecha_devolucion: document.getElementById('check-dev').value
    };
    await req(`/api/herramientas/${id}`, 'PUT', payload);
    closeModal('modal-checkout');
    loadHerramientas();
}

async function checkIn(id) {
    if (confirm('¿Confirmar recepción de herramienta al almacén?')) {
        await req(`/api/herramientas/${id}`, 'PUT', { action: 'checkin' });
        loadHerramientas();
    }
}

// ======================= EPP =======================
async function loadEpp() {
    try {
        const res = await fetch('/api/epp');
        const data = await res.json();
        const tbody = document.getElementById('tb-epp');
        tbody.innerHTML = '';
        data.forEach(item => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td class="whitespace-nowrap py-4 pl-4 pr-3 text-sm font-bold text-slate-700"><i class="fa-solid fa-user text-slate-300 mr-2"></i> ${item.empleado_receptor}</td>
                <td class="whitespace-nowrap px-3 py-4 text-sm text-slate-700">${item.tipo}</td>
                <td class="whitespace-nowrap px-3 py-4 text-sm text-gray-500">${item.talla || '-'}</td>
                <td class="whitespace-nowrap px-3 py-4 text-sm text-gray-500">${item.fecha_entrega}</td>
                <td class="whitespace-nowrap px-3 py-4 text-sm text-green-600 font-medium"><i class="fa-solid fa-check-double mr-1"></i> ${item.firma}</td>
            `;
            tbody.appendChild(tr);
        });
    } catch (e) { console.error(e); }
}

async function submitEpp(e) {
    e.preventDefault();
    const today = new Date().toISOString().split('T')[0];
    const payload = {
        tipo: document.getElementById('epp-tipo').value,
        talla: document.getElementById('epp-talla').value,
        empleado_receptor: document.getElementById('epp-emp').value,
        firma: document.getElementById('epp-firma').value,
        fecha_entrega: today
    };
    await req('/api/epp', 'POST', payload);
    closeModal('modal-epp');
    document.getElementById('form-epp').reset();
    loadEpp();
}

// ======================= QUIMICOS =======================
async function loadQuimicos() {
    try {
        const res = await fetch('/api/quimicos');
        const data = await res.json(); // viene preordenado por fecha_caducidad
        const tbody = document.getElementById('tb-quimicos');
        tbody.innerHTML = '';
        const now = new Date();

        data.forEach(item => {
            const caducidad = new Date(item.fecha_caducidad);
            const diffTime = Math.abs(caducidad - now);
            const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));

            let colorCad = 'text-gray-500';
            let badgeRiesgo = 'badge-blue';

            if (caducidad < now) colorCad = 'text-red-700 font-bold bg-red-100 px-2 py-1 rounded';
            else if (diffDays <= 30) colorCad = 'text-yellow-700 font-bold bg-yellow-100 px-2 py-1 rounded';

            if (item.clasificacion_riesgo === 'Inflamable') badgeRiesgo = 'badge-red';
            if (item.clasificacion_riesgo === 'Tóxico') badgeRiesgo = 'badge-red';
            if (item.clasificacion_riesgo === 'Corrosivo') badgeRiesgo = 'badge-yellow';

            const docLink = item.hoja_seguridad ? `<a href="${item.hoja_seguridad}" target="_blank" class="text-blue-600 hover:underline"><i class="fa-solid fa-file-pdf"></i> Ver PDF</a>` : '-';

            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td class="whitespace-nowrap py-4 pl-4 pr-3 text-sm font-medium text-gray-900">${item.nombre}</td>
                <td class="whitespace-nowrap px-3 py-4 text-sm"><span class="badge ${badgeRiesgo}">${item.clasificacion_riesgo}</span></td>
                <td class="whitespace-nowrap px-3 py-4 text-sm text-gray-500"><i class="fa-solid fa-location-dot text-slate-300 mr-1"></i> ${item.ubicacion_almacen}</td>
                <td class="whitespace-nowrap px-3 py-4 text-sm ${colorCad}">${item.fecha_caducidad}</td>
                <td class="whitespace-nowrap px-3 py-4 text-sm">${docLink}</td>
            `;
            tbody.appendChild(tr);
        });
    } catch (e) { console.error(e); }
}

async function submitQuimico(e) {
    e.preventDefault();
    const payload = {
        nombre: document.getElementById('q-nom').value,
        clasificacion_riesgo: document.getElementById('q-riesgo').value,
        fecha_caducidad: document.getElementById('q-cad').value,
        ubicacion_almacen: document.getElementById('q-ubi').value,
        hoja_seguridad: document.getElementById('q-hoja').value
    };
    await req('/api/quimicos', 'POST', payload);
    closeModal('modal-quimico');
    document.getElementById('form-quimico').reset();
    loadQuimicos();
}

// Helper Requests
async function req(url, method, payload) {
    try {
        const res = await fetch(url, {
            method: method,
            headers: { 'Content-Type': 'application/json' },
            body: payload ? JSON.stringify(payload) : null
        });
        if (!res.ok) alert("Error en la operación");
        return res;
    } catch (e) {
        alert("Error de red");
    }
}

async function deleteItem(table, id) {
    if (confirm('¿Eliminar registro permanentemente?')) {
        await req(`/api/${table}/${id}`, 'DELETE');
        if (table === 'inventario') loadInventario();
        if (table === 'herramientas') loadHerramientas();
        if (table === 'epp') loadEpp();
        if (table === 'quimicos') loadQuimicos();
    }
}

// Init
window.onload = () => {
    switchView('dashboard');
};
