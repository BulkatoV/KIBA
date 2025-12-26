// Конфигурация API
const API_BASE_URL = '/api';
let currentOrderId = null;

// Функция для работы с вкладками
function openTab(tabName) {
    // Скрыть все вкладки
    const tabPanes = document.querySelectorAll('.tab-pane');
    tabPanes.forEach(pane => {
        pane.classList.remove('active');
    });

    // Убрать активный класс со всех кнопок
    const tabButtons = document.querySelectorAll('.tab-button');
    tabButtons.forEach(button => {
        button.classList.remove('active');
    });

    // Показать выбранную вкладку
    document.getElementById(tabName).classList.add('active');

    // Активировать соответствующую кнопку
    event.target.classList.add('active');

    // Загрузить данные при переключении вкладок
    switch(tabName) {
        case 'view-orders':
            loadOrders();
            break;
        case 'add-order':
            loadRealEstateForSelect();
            setupDateCalculations();
            break;
        case 'view-real-estate':
            loadRealEstate();
            break;
    }
}

// Функция для показа модального окна
function showModal(title, message, isError = false) {
    document.getElementById('modal-title').textContent = title;
    document.getElementById('modal-message').textContent = message;
    const modal = document.getElementById('message-modal');
    modal.style.display = 'block';

    if (isError) {
        document.getElementById('modal-title').style.color = '#dc3545';
    } else {
        document.getElementById('modal-title').style.color = '#1a5f23';
    }
}

// Функция для закрытия модального окна
function closeModal() {
    document.getElementById('message-modal').style.display = 'none';
}

// Проверка подключения к API
async function checkApiConnection() {
    try {
        const response = await fetch(`${API_BASE_URL}/orders/`);
        const statusElement = document.getElementById('api-status');

        if (response.ok) {
            statusElement.textContent = 'Подключено';
            statusElement.style.color = '#28a745';
        } else {
            statusElement.textContent = 'Ошибка подключения';
            statusElement.style.color = '#dc3545';
        }
    } catch (error) {
        document.getElementById('api-status').textContent = 'Не подключено';
        document.getElementById('api-status').style.color = '#dc3545';
    }
}

// Загрузка списка заказов
async function loadOrders() {
    try {
        const response = await fetch(`${API_BASE_URL}/orders/`);
        const orders = await response.json();

        const ordersList = document.getElementById('orders-list');
        ordersList.innerHTML = '';

        orders.forEach(order => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${order.id}</td>
                <td>${order.customer_name}</td>
                <td>${order.real_estate.property_type} - ${order.real_estate.address}</td>
                <td>${new Date(order.check_in_date).toLocaleDateString('ru-RU')}</td>
                <td>${new Date(order.check_out_date).toLocaleDateString('ru-RU')}</td>
                <td>${order.total_price} руб.</td>
                <td>${new Date(order.created_at).toLocaleDateString('ru-RU')}</td>
            `;
            ordersList.appendChild(row);
        });
    } catch (error) {
        showModal('Ошибка', 'Не удалось загрузить список заказов', true);
    }
}

// Загрузка недвижимости для выпадающего списка
async function loadRealEstateForSelect() {
    try {
        const response = await fetch(`${API_BASE_URL}/real-estate/?is_available=false`);
        const realEstate = await response.json();

        const select = document.getElementById('real-estate-id');
        select.innerHTML = '<option value="">Выберите недвижимость</option>';

        realEstate.forEach(estate => {
            const option = document.createElement('option');
            option.value = estate.id;
            option.textContent = `${estate.property_type} - ${estate.address} (${estate.price_per_day} руб./день)`;
            select.appendChild(option);
        });
    } catch (error) {
        console.error('Ошибка при загрузке недвижимости:', error);
    }
}

// Загрузка списка недвижимости для просмотра
async function loadRealEstate() {
    try {
        const typeFilter = document.getElementById('property-type-filter').value;
        const availabilityFilter = document.getElementById('availability-filter').value;

        let url = `${API_BASE_URL}/real-estate/`;
        const params = [];

        if (typeFilter) params.push(`property_type=${typeFilter}`);
        if (availabilityFilter !== '') params.push(`is_available=${availabilityFilter}`);

        if (params.length > 0) {
            url += '?' + params.join('&');
        }

        const response = await fetch(url);
        const realEstate = await response.json();

        const realEstateList = document.getElementById('real-estate-list');
        realEstateList.innerHTML = '';

        realEstate.forEach(estate => {
            const card = document.createElement('div');
            card.className = `property-card ${estate.is_booked ? 'booked' : 'available'}`;
            card.innerHTML = `
                <div class="property-header">
                    <span class="property-type">${estate.property_type}</span>
                    <span class="property-status ${estate.is_booked ? 'status-booked' : 'status-available'}">
                        ${estate.is_booked ? 'Занято' : 'Свободно'}
                    </span>
                </div>
                <div class="property-address">${estate.address}</div>
                <div class="property-details">
                    <div>Спальных мест: ${estate.bedrooms}</div>
                    <div>Комнат: ${estate.rooms}</div>
                </div>
                <div class="property-price">${estate.price_per_day} руб./день</div>
                <div class="property-id">ID: ${estate.id}</div>
            `;
            realEstateList.appendChild(card);
        });
    } catch (error) {
        showModal('Ошибка', 'Не удалось загрузить список недвижимости', true);
    }
}

// Настройка расчета стоимости при выборе дат
function setupDateCalculations() {
    const checkInInput = document.getElementById('check-in-date');
    const checkOutInput = document.getElementById('check-out-date');
    const priceDisplay = document.getElementById('calculated-price');

    function calculatePrice() {
        const estateSelect = document.getElementById('real-estate-id');
        const pricePerDay = estateSelect.selectedOptions[0]?.text.match(/\((\d+) руб\.\/день\)/)?.[1];

        if (checkInInput.value && checkOutInput.value && pricePerDay) {
            const checkIn = new Date(checkInInput.value);
            const checkOut = new Date(checkOutInput.value);
            const days = Math.ceil((checkOut - checkIn) / (1000 * 60 * 60 * 24));

            if (days > 0) {
                priceDisplay.textContent = days * parseInt(pricePerDay);
            } else {
                priceDisplay.textContent = '0';
            }
        } else {
            priceDisplay.textContent = '0';
        }
    }

    checkInInput.addEventListener('change', calculatePrice);
    checkOutInput.addEventListener('change', calculatePrice);
    document.getElementById('real-estate-id').addEventListener('change', calculatePrice);
}

// Создание нового заказа
document.getElementById('add-order-form').addEventListener('submit', async function(e) {
    e.preventDefault();

    const orderData = {
        customer_name: document.getElementById('customer-name').value,
        real_estate_id: parseInt(document.getElementById('real-estate-id').value),
        check_in_date: document.getElementById('check-in-date').value,
        check_out_date: document.getElementById('check-out-date').value
    };

    try {
        const response = await fetch(`${API_BASE_URL}/orders/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(orderData)
        });

        if (response.ok) {
            const result = await response.json();
            showModal('Успех', `Заказ #${result.id} успешно создан!`);
            document.getElementById('add-order-form').reset();
            document.getElementById('calculated-price').textContent = '0';
            loadOrders();
        } else {
            const error = await response.json();
            showModal('Ошибка', error.detail || 'Не удалось создать заказ', true);
        }
    } catch (error) {
        showModal('Ошибка', 'Ошибка сети при создании заказа', true);
    }
});

// Поиск заказа по ID
async function getOrderById() {
    const orderId = document.getElementById('order-id').value;

    if (!orderId) {
        showModal('Ошибка', 'Введите ID заказа', true);
        return;
    }

    try {
        const response = await fetch(`${API_BASE_URL}/orders/${orderId}/`);

        if (response.ok) {
            const order = await response.json();
            currentOrderId = order.id;

            const orderDetails = document.getElementById('order-details');
            orderDetails.innerHTML = `
                <h4>Информация о заказе #${order.id}</h4>
                <div><strong>Клиент:</strong> ${order.customer_name}</div>
                <div><strong>Недвижимость:</strong> ${order.real_estate.property_type} - ${order.real_estate.address}</div>
                <div><strong>Дата заезда:</strong> ${new Date(order.check_in_date).toLocaleDateString('ru-RU')}</div>
                <div><strong>Дата выезда:</strong> ${new Date(order.check_out_date).toLocaleDateString('ru-RU')}</div>
                <div><strong>Стоимость:</strong> ${order.total_price} руб.</div>
            `;

            document.getElementById('reschedule-form').style.display = 'block';
        } else {
            showModal('Ошибка', 'Заказ не найден', true);
        }
    } catch (error) {
        showModal('Ошибка', 'Ошибка при поиске заказа', true);
    }
}

// Удаление заказа
async function deleteOrder() {
    const orderId = document.getElementById('order-id').value;

    if (!orderId) {
        showModal('Ошибка', 'Введите ID заказа', true);
        return;
    }

    if (!confirm(`Вы уверены, что хотите удалить заказ #${orderId}?`)) {
        return;
    }

    try {
        const response = await fetch(`${API_BASE_URL}/orders/${orderId}/`, {
            method: 'DELETE'
        });

        if (response.ok) {
            showModal('Успех', `Заказ #${orderId} успешно удален`);
            document.getElementById('order-id').value = '';
            document.getElementById('order-details').innerHTML = '';
            document.getElementById('reschedule-form').style.display = 'none';
            loadOrders();
        } else {
            showModal('Ошибка', 'Не удалось удалить заказ', true);
        }
    } catch (error) {
        showModal('Ошибка', 'Ошибка при удалении заказа', true);
    }
}

// Перенос заказа
async function confirmReschedule() {
    const newDate = document.getElementById('new-date').value;

    if (!newDate) {
        showModal('Ошибка', 'Выберите новую дату', true);
        return;
    }

    if (!currentOrderId) {
        showModal('Ошибка', 'Сначала найдите заказ', true);
        return;
    }

    try {
        const response = await fetch(`${API_BASE_URL}/orders/${currentOrderId}/reschedule/`, {
            method: 'PATCH',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ new_date: newDate })
        });

        if (response.ok) {
            const result = await response.json();
            showModal('Успех', `Заказ #${result.id} перенесен на ${new Date(result.check_in_date).toLocaleDateString('ru-RU')}`);
            document.getElementById('new-date').value = '';
            getOrderById();
            loadOrders();
        } else {
            const error = await response.json();
            showModal('Ошибка', error.detail || 'Не удалось перенести заказ', true);
        }
    } catch (error) {
        showModal('Ошибка', 'Ошибка при переносе заказа', true);
    }
}

function rescheduleOrder() {
    document.getElementById('reschedule-form').style.display = 'block';
}

// Инициализация при загрузке страницы
document.addEventListener('DOMContentLoaded', function() {
    checkApiConnection();
    loadOrders();
    loadRealEstate();

    // Устанавливаем минимальную дату как сегодня
    const today = new Date().toISOString().split('T')[0];
    document.getElementById('check-in-date').min = today;
    document.getElementById('check-out-date').min = today;
    document.getElementById('new-date').min = today;

    // Обновлять статус API каждые 30 секунд
    setInterval(checkApiConnection, 30000);
});

// Закрытие модального окна при клике вне его
window.addEventListener('click', function(event) {
    const modal = document.getElementById('message-modal');
    if (event.target == modal) {
        closeModal();
    }
});