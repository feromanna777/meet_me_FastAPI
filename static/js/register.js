
// Обработка отправки формы
document.getElementById('registerForm').addEventListener('submit', async function(e) {
    e.preventDefault(); // Предотвращаем стандартную отправку формы

    //  Получаем логин
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;

    // Скрываем предыдущую ошибку
    document.getElementById('errorMsg').style.display = 'none';

    try {
        // Отправляем POST-запрос на наш API
        const response = await fetch('/api/register', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            // ИЗМЕНЕНО: Отправляем объект с username, а не email
            body: JSON.stringify({ username, password })
        });

        const result = await response.json();

        if (response.ok) {
            // Если всё хорошо — переходим в профиль (или на главную)
            window.location.href = '/profile';
        } else {
            // Если ошибка (например, "Этот логин уже занят") — показываем её
            document.getElementById('errorMsg').textContent = result.detail;
            document.getElementById('errorMsg').style.display = 'block';
        }
    } catch (error) {
        document.getElementById('errorMsg').textContent = 'Ошибка сети: ' + error.message;
        document.getElementById('errorMsg').style.display = 'block';
    }
});
