
ymaps.ready(init);

let previewMap;
let tempPlacemark = null;

function init() {
    console.log("✅ Инициализация карты...");

    // Создаем карту предпросмотра
    previewMap = new ymaps.Map("preview-map", {
        center: [55.751244, 37.618423],
        zoom: 11,
        controls: ['zoomControl']
    });

    console.log("✅ Карта создана");

    // Подключаем автодополнение к полю адреса
    const suggestView = new ymaps.SuggestView('address', {
        offset: [20, 30], provider: 'yandex#map',boundedBy: [
[54.90, 36.00],  // Юго-западный угол (Серпухов, Подольск)
[56.50, 39.50]   // Северо-восточный угол (Дубна, Орехово-Зуево)
] });


    console.log("✅ SuggestView подключен");

    // Когда пользователь выбирает адрес из подсказок
    suggestView.events.add('select', function (e) {
        const selectedAddress = e.get('item').value;
        console.log("📍 Выбран адрес:", selectedAddress);

        // Получаем координаты этого адреса
        ymaps.geocode(selectedAddress, { results: 1 }).then(function (res) {
            console.log("✅ Геокодинг успешен, объектов найдено:", res.geoObjects.length);

            const firstGeoObject = res.geoObjects.get(0);
            const coords = firstGeoObject.geometry.getCoordinates();
            const bounds = firstGeoObject.properties.get('boundedBy');

            console.log(" Координаты:", coords);

            // Плавно перемещаем карту к этому месту
            previewMap.setBounds(bounds, {
                checkZoomRange: true,
                duration: 500
            });

            // Удаляем старый маркер
            if (tempPlacemark) {
                previewMap.geoObjects.remove(tempPlacemark);
                console.log("🗑️ Старый маркер удален");
            }

            // Создаем новый маркер предпросмотра
            tempPlacemark = new ymaps.Placemark(coords, {
                balloonContent: `
                    <strong>📍 Выбрано:</strong><br>${selectedAddress}<br>
                    <em style="color: #666;">Именно здесь появится маркер события!</em>
                `,
                hintContent: 'Предпросмотр локации'
            }, {
                preset: 'islands#blackStretchyIcon',
                iconColor: '#ff3333'
            });

            previewMap.geoObjects.add(tempPlacemark);
            console.log("✅ Маркер добавлен на карту");

            // Открываем балун
            setTimeout(() => {
                if (tempPlacemark) {
                    tempPlacemark.balloon.open();
                    console.log(" Балун открыт");
                }
            }, 600);

        }).catch(function(err) {
            console.error("❌ Ошибка геокодинга:", err);
            alert("Не удалось найти адрес на карте. Попробуйте ввести точнее.");
        });
    });

            // ============================================
        // ============================================
    // КЛИК ПО КАРТЕ + ПОЛУЧЕНИЕ АДРЕСА (Прямой запрос к API Геокодера Яндекса v1)
          // ============================================
    // КЛИК ПО КАРТЕ + ПОЛУЧЕНИЕ АДРЕСА (Прямой запрос к API Геокодера Яндекса v1)
    // ============================================
    previewMap.events.add('click', function (e) {
        console.log("🖱️ Клик по карте зафиксирован!");
        const coords = e.get('coords');
        console.log("📍 Координаты клика (lat, lng):", coords);

        // 1. Удаляем старый маркер
        if (tempPlacemark) {
            previewMap.geoObjects.remove(tempPlacemark);
        }

        // 2. Ставим временный маркер
        tempPlacemark = new ymaps.Placemark(coords, {
            hintContent: 'Определяем адрес...'
        }, {
            preset: 'islands#redDotIcon'
        });
        previewMap.geoObjects.add(tempPlacemark);

        // 3. ПРЯМОЙ ЗАПРОС К ЯНДЕКС ГЕОКОДЕРУ (как в документации)
        const lat = coords[0];
        const lng = coords[1];

        // ВАЖНО: Яндекс HTTP API требует формат "долгота,широта" (lng,lat)!
        const apiKey = "9e1d6158-18d0-47c9-abe6-2844c4356558";
        const yandexGeocoderUrl = `https://geocode-maps.yandex.ru/v1/?apikey=${apiKey}&geocode=${lng},${lat}&format=json`;

        console.log("🔗 Отправляем запрос в Яндекс:", yandexGeocoderUrl);

        fetch(yandexGeocoderUrl)
            .then(response => response.json())
            .then(data => {
                // Разбираем ответ Яндекс Геокодера v1
                const featureMember = data.response.GeoObjectCollection.featureMember;

                if (featureMember && featureMember.length > 0) {
                    // Достаем текстовый адрес из глубины JSON-ответа Яндекса
                    const addressText = featureMember[0].GeoObject.metaDataProperty.GeocoderMetaData.text;
                    console.log("✅ Адрес успешно найден через Яндекс API:", addressText);

                    // Вставляем адрес в поле формы!
                    document.getElementById('address').value = addressText;

                    // Обновляем маркер на красивый
                    tempPlacemark.properties.set('balloonContent', `<strong>📍 Выбрано:</strong><br>${addressText}`);
                    tempPlacemark.properties.set('hintContent', addressText);
                    tempPlacemark.options.set('preset', 'islands#blackStretchyIcon');
                    tempPlacemark.options.set('iconColor', '#ff3333');
                    tempPlacemark.balloon.open();
                } else {
                    console.warn("⚠️ Яндекс не нашел адрес по этим координатам");
                    tempPlacemark.properties.set('hintContent', 'Адрес не определен');
                }
            })
            .catch(err => {
                console.error('❌ Ошибка запроса к Яндекс API:', err);
                tempPlacemark.properties.set('hintContent', 'Ошибка сети');
            });
    });
}












// Обработка отправки формы
document.getElementById('eventForm').addEventListener('submit', async function(e) {

        // ============================================
    // ПРОВЕРКА: существует ли адрес на карте?
    // ============================================
    const addressInput = document.getElementById('address');
    const originalPlaceholder = addressInput.placeholder;
    addressInput.placeholder = '⏳ Проверяем адрес...';

    try {
        const validateResponse = await fetch(`/api/validate-address?address=${encodeURIComponent(address)}`);
        const validateData = await validateResponse.json();

        // Возвращаем placeholder обратно
        addressInput.placeholder = originalPlaceholder;

        if (!validateData.valid) {
            // Адрес не найден - показываем ошибку
            document.getElementById('errorMsg').textContent = ' Адрес не найден на карте. Пожалуйста, выберите адрес из подсказок или введите точнее.';
            document.getElementById('errorMsg').style.display = 'block';

            // Подсвечиваем поле красным
            addressInput.style.borderColor = '#dc3545';
            setTimeout(() => {
                addressInput.style.borderColor = '#e0e0e0';
            }, 2000);

            return; // ВАЖНО: прерываем отправку формы!
        }
    } catch (error) {
        console.error('❌ Ошибка проверки адреса:', error);
        addressInput.placeholder = originalPlaceholder;
    }


    e.preventDefault();

    document.getElementById('successMsg').style.display = 'none';
    document.getElementById('errorMsg').style.display = 'none';

    const title = document.getElementById('title').value;
    const description = document.getElementById('description').value;
    const date = document.getElementById('date').value;
    const time = document.getElementById('time').value;
    const address = document.getElementById('address').value;
    const category = document.querySelector('input[name="category"]:checked').value;

    const dateObj = new Date(date);
    const months = ['января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря'];
    const formattedDate = `${dateObj.getDate()} ${months[dateObj.getMonth()]} ${dateObj.getFullYear()}, ${time}`;

               // Собираем данные для отправки
        const eventData = {
            title: title,
            description: description,
            date: `${date} ${time}:00`,   // 🔑 "2026-10-26" + "19:00" + ":00" = "2026-10-26 19:00:00"
            address: address,
            category: category
        };

    try {
        const response = await fetch('/api/events', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(eventData)
        });

        const result = await response.json();

        if (response.ok) {
            document.getElementById('successMsg').style.display = 'block';
            document.getElementById('eventForm').reset();

            setTimeout(() => {
                if (confirm('Событие добавлено! Перейти к карте?')) {
                    window.location.href = '/';
                }
            }, 1500);
        } else {
            document.getElementById('errorMsg').textContent = '❌ ' + (result.detail || 'Ошибка');
            document.getElementById('errorMsg').style.display = 'block';
        }
    } catch (error) {
        document.getElementById('errorMsg').textContent = '❌ Ошибка сети: ' + error.message;
        document.getElementById('errorMsg').style.display = 'block';
    }
});


