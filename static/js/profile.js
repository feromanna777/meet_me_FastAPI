        // Сохранение изменений профиля
        document.getElementById('profileForm').addEventListener('submit', async function(e) {
            e.preventDefault();
            const telegram = document.getElementById('telegram').value;
            const vk = document.getElementById('vk').value;

            try {
                const response = await fetch('/api/profile/update', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    // Браузер сам добавит cookie access_token!
                    body: JSON.stringify({ telegram, vk })
                });

                if (response.ok) {
                    alert('✅ Профиль успешно обновлён!');
                } else {
                    const data = await response.json();
                    alert('❌ ' + (data.detail || 'Ошибка при обновлении'));
                }
            } catch (error) {
                alert('❌ Ошибка сети: ' + error.message);
            }
        });

        // Отменить запись на событие
        async function unregisterFromEvent(eventId) {
            if (!confirm('Отменить запись на это событие?')) return;

            try {
                const response = await fetch(`/api/events/${eventId}/register`, { // Внимание: у вас в events.py маршрут POST/DELETE на /register
                    method: 'DELETE',
                    // Заголовки авторизации не нужны, cookie уйдут автоматически
                });

                if (response.ok) {
                    alert('✅ Запись успешно отменена!');
                    location.reload();
                } else {
                    const data = await response.json();
                    alert('❌ ' + (data.detail || 'Ошибка при отмене записи'));
                }
            } catch (error) {
                alert('❌ Ошибка сети: ' + error.message);
            }
        }

        // Удалить событие (для создателя)
        async function deleteEvent(eventId) {
            if (!confirm('Вы уверены, что хотите удалить это событие? Все записи на него будут отменены.')) return;

            try {
                const response = await fetch(`/api/events/${eventId}`, {
                    method: 'DELETE',
                    // Заголовки авторизации не нужны, cookie уйдут автоматически
                });

                if (response.ok) {
                    alert('✅ Событие удалено!');
                    location.reload();
                } else {
                    const data = await response.json();
                    alert('❌ ' + (data.detail || 'Ошибка при удалении'));
                }
            } catch (error) {
                alert('❌ Ошибка сети: ' + error.message);
            }
        }