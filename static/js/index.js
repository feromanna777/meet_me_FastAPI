
let myMap = null;
let currentFilter = 'all';
let currentCustomDate = null;
const currentUser = "{{ user.username if user else '' }}";


//  ФОРМАТИРОВАНИЕ ДАТЫ
// Превращает "2026-10-26 19:00:00" в "26 октября 2026 г., 19:00"
function formatDate(iso) {
    const d = new Date(iso.replace(' ', 'T'));
    const dateStr = d.toLocaleDateString('ru-RU', {
        day: 'numeric', month: 'long', year: 'numeric'
    });
    const timeStr = d.toLocaleTimeString('ru-RU', {
        hour: '2-digit', minute: '2-digit'
    });
    return `${dateStr}, ${timeStr}`;
}


// ===== ИНИЦИАЛИЗАЦИЯ КАРТЫ =====
ymaps.ready(init);

function init() {
    myMap = new ymaps.Map("map", {   // ← БЕЗ var! используем глобальную
        center: [55.751244, 37.618423],
        zoom: 11,
        controls: ['zoomControl', 'fullscreenControl']
    });
    loadEvents('all');   // ← одна строка вместо 80 строк fetch+forEach
}


// ===== ГЛАВНАЯ ФУНКЦИЯ: загрузка и отрисовка событий =====
async function loadEvents(filter, customDate = null) {
    currentFilter = filter;
    currentCustomDate = customDate;

    myMap.geoObjects.removeAll();   // очищаем карту

    // Собираем URL с параметрами
    let url = '/api/events?filter=' + filter;
    if (filter === 'custom' && customDate) {
        url += '&custom_date=' + customDate;
    }

    try {
        const response = await fetch(url);
        const events = await response.json();
        events.forEach(event => createPlacemark(event));   // ← для каждого события рисуем маркер
    } catch (error) {
        console.error('Ошибка загрузки событий:', error);
    }
}


// ===== СОЗДАНИЕ МАРКЕРА =====
function createPlacemark(event) {
    if (!event.lat || !event.lng) return;

    const preset = event.category === 'dating'
        ? 'islands#redIcon'
        : 'islands#blueIcon';

    const placemark = new ymaps.Placemark(
        [event.lat, event.lng],
        {
            balloonContentHeader: event.title,
            balloonContentBody: buildBalloonHtml(event),
            hintContent: event.title
        },
        { preset: preset }
    );

    myMap.geoObjects.add(placemark);
}


// ===== HTML БАЛУНА (вынесено отдельно!) =====
function buildBalloonHtml(event) {
    const categoryText = event.category === 'dating'
        ? '❤️ Для отношений'
        : '💬 Для общения';
    const categoryColor = event.category === 'dating' ? '#dc3545' : '#007bff';

    return `
        <p>${event.description}</p>
        <p><strong>📅 Дата:</strong> ${formatDate(event.date)}</p>
        <p><strong>📍 Адрес:</strong> ${event.address}</p>
        <p><strong style="color: ${categoryColor};">Тип:</strong> ${categoryText}</p>
        <p>👥 Участников: ${event.participants_count}</p>
        ${buildActionButtons(event)}
    `;
}


// ===== КНОПКИ В БАЛУНЕ =====
function buildActionButtons(event) {
    // Не вошёл → кнопок нет
    if (!currentUser) return '<button onclick="window.location.href=\'/login\'">войдите в аккаунт чтобы записаться</button>';

    // Это моё событие → кнопка "Удалить"
    if (currentUser === event.creator_username) {
        return `
            <div style="margin-top: 15px;">
                <button onclick="deleteEvent(${event.id})"
                        style="background:#dc3545; color:white; border:none;
                               padding:8px 16px; border-radius:6px;
                               cursor:pointer; font-weight:600;">
                    🗑 Удалить
                </button>
            </div>
        `;
    }

    // Уже записан → "Отменить запись", иначе → "Записаться"
    if (event.is_registered) {
        return `
            <div style="margin-top: 15px;">
                <button onclick="unregisterFromEvent(${event.id})"
                        style="background:white; color:#dc3545; border:1px solid #dc3545;
                               padding:8px 16px; border-radius:6px;
                               cursor:pointer; font-weight:600;">
                    ❌ Отменить запись
                </button>
            </div>
        `;
    }

    return `
        <div style="margin-top: 15px;">
            <button onclick="registerToEvent(${event.id})"
                    style="background:#4CAF50; color:white; border:none;
                           padding:8px 16px; border-radius:6px;
                           cursor:pointer; font-weight:600;">
                ✅ Записаться
            </button>
        </div>
    `;
}


// ===== ФИЛЬТРЫ =====
function applyFilter(filter) {
    document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
    const btn = document.getElementById('btn-' + filter);
    if (btn) btn.classList.add('active');
    loadEvents(filter);
}

function applyCustomDate() {
    const value = document.getElementById('custom-date').value;
    if (!value) {
        alert('Выберите дату!');
        return;
    }
    document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
    loadEvents('custom', value);
}


// ===== ДЕЙСТВИЯ С СОБЫТИЯМИ (без location.reload!) =====
async function registerToEvent(eventId) {
    try {
        const response = await fetch(`/api/events/${eventId}/register`, { method: 'POST' });
        if (response.ok) {
            alert('✅ Вы записаны на событие!');
            loadEvents(currentFilter, currentCustomDate);   // ← перерисовка с тем же фильтром
        } else {
            const data = await response.json();
            alert('❌ ' + (data.detail || 'Ошибка'));
        }
    } catch (error) {
        alert('❌ Ошибка сети: ' + error.message);
    }
}

async function unregisterFromEvent(eventId) {
    if (!confirm('Отменить запись на это событие?')) return;
    try {
        const response = await fetch(`/api/events/${eventId}/unregister`, { method: 'DELETE' });
        if (response.ok) {
            alert('✅ Запись отменена');
            loadEvents(currentFilter, currentCustomDate);
        } else {
            const data = await response.json();
            alert('❌ ' + (data.detail || 'Ошибка'));
        }
    } catch (error) {
        alert('❌ Ошибка сети: ' + error.message);
    }
}

async function deleteEvent(eventId) {
    if (!confirm('Вы уверены, что хотите удалить это событие?')) return;
    try {
        const response = await fetch(`/api/events/${eventId}`, { method: 'DELETE' });
        if (response.ok) {
            alert('✅ Событие удалено!');
            loadEvents(currentFilter, currentCustomDate);
        } else {
            const data = await response.json();
            alert('❌ ' + (data.detail || 'Ошибка'));
        }
    } catch (error) {
        alert('❌ Ошибка сети: ' + error.message);
    }
}


// ===== ПРОЧЕЕ =====
function handleAddClick() {
    if (currentUser) {
        window.location.href = '/create_event';
    } else {
        alert('Необходимо войти в систему, чтобы добавить событие!');
    }
}

function openInfoModal() {
    document.getElementById('infoModal').classList.add('open');
}

function closeInfoModal() {
    document.getElementById('infoModal').classList.remove('open');
}

document.getElementById('infoModal').addEventListener('click', function(e) {
    if (e.target === this) closeInfoModal();
});
