
async function deleteUser(userId, username) {
    if (!confirm(`Удалить пользователя "${username}"? Это действие необратимо!`)) return;

    try {
        const response = await fetch(`/api/admin/users/${userId}`, {
            method: 'DELETE'
        });

        if (response.ok) {
            alert('✅ Пользователь удалён');
            location.reload();
        } else {
            const data = await response.json();
            alert('❌ ' + (data.detail || 'Ошибка'));
        }
    } catch (error) {
        alert('❌ Ошибка сети: ' + error.message);
    }
}

async function deleteEvent(eventId, title) {
    if (!confirm(`Удалить событие "${title}"? Это действие необратимо!`)) return;

    try {
        const response = await fetch(`/api/admin/events/${eventId}`, {
            method: 'DELETE'
        });

        if (response.ok) {
            alert('✅ Событие удалено');
            location.reload();
        } else {
            const data = await response.json();
            alert('❌ ' + (data.detail || 'Ошибка'));
        }
    } catch (error) {
        alert('❌ Ошибка сети: ' + error.message);
    }
}
