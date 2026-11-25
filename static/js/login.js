
document.getElementById('loginForm').addEventListener('submit', async function(e) {
    e.preventDefault();

    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;

    document.getElementById('errorMsg').style.display = 'none';

    try {
        const response = await fetch('/api/login', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ username, password })
        });

        const result = await response.json();

        if (response.ok) {
            // При успешном входе перенаправляем на главную страницу
            window.location.href = '/';
        } else {
            document.getElementById('errorMsg').textContent = result.detail;
            document.getElementById('errorMsg').style.display = 'block';
        }
    } catch (error) {
        document.getElementById('errorMsg').textContent = 'Ошибка сети: ' + error.message;
        document.getElementById('errorMsg').style.display = 'block';
    }
});
