import sqlite3

# Подключение к базе данных
conn = sqlite3.connect('db.sqlite3', check_same_thread=False)
cursor = conn.cursor()

# Создаём таблицы
cursor.execute('''
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    minecraft_nick TEXT,
    age INTEGER,
    description TEXT,
    rating INTEGER DEFAULT 0,
    complaints INTEGER DEFAULT 0,
    is_active INTEGER DEFAULT 1,
    is_banned INTEGER DEFAULT 0
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS likes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    from_user INTEGER,
    to_user INTEGER,
    UNIQUE(from_user, to_user)
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS ratings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    from_user INTEGER,
    to_user INTEGER,
    UNIQUE(from_user, to_user)
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS complaints (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    from_user INTEGER,
    to_user INTEGER,
    reason TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
)
''')

conn.commit()

# ------------------- ФУНКЦИИ ДЛЯ РАБОТЫ С БД -------------------

def add_user(user_id, username, nick, age, desc):
    """Добавляет или обновляет пользователя"""
    cursor.execute('''
    INSERT OR REPLACE INTO users (user_id, username, minecraft_nick, age, description, is_active)
    VALUES (?, ?, ?, ?, ?, 1)
    ''', (user_id, username, nick, age, desc))
    conn.commit()

def get_user(user_id):
    """Получает данные пользователя по ID"""
    cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
    return cursor.fetchone()

def get_all_users():
    """Получает всех активных пользователей"""
    cursor.execute('SELECT * FROM users WHERE is_active = 1 AND is_banned = 0')
    return cursor.fetchall()

def get_random_user(exclude_id):
    """Получает случайного пользователя, кроме exclude_id"""
    cursor.execute('''
    SELECT * FROM users 
    WHERE user_id != ? AND is_active = 1 AND is_banned = 0
    ORDER BY RANDOM() LIMIT 1
    ''', (exclude_id,))
    return cursor.fetchone()

def add_like(from_user, to_user):
    """Добавляет лайк. Возвращает True, если лайк взаимный (матч)"""
    try:
        cursor.execute('INSERT INTO likes (from_user, to_user) VALUES (?, ?)', (from_user, to_user))
        conn.commit()
        
        # Проверяем, есть ли ответный лайк
        cursor.execute('SELECT * FROM likes WHERE from_user = ? AND to_user = ?', (to_user, from_user))
        if cursor.fetchone():
            return True  # Мэтч!
        return False
    except sqlite3.IntegrityError:
        # Уже лайкал этого пользователя
        return False

def get_user_likes(user_id):
    """Получает список ID, кого лайкнул пользователь"""
    cursor.execute('SELECT to_user FROM likes WHERE from_user = ?', (user_id,))
    return [row[0] for row in cursor.fetchall()]

def add_rating(from_user, to_user):
    """Добавляет +1 к рейтингу. Можно поставить только один раз"""
    try:
        cursor.execute('INSERT INTO ratings (from_user, to_user) VALUES (?, ?)', (from_user, to_user))
        conn.commit()
        cursor.execute('UPDATE users SET rating = rating + 1 WHERE user_id = ?', (to_user,))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False

def add_complaint(from_user, to_user, reason):
    """Добавляет жалобу. Возвращает True, если пользователь забанен"""
    cursor.execute('''
    INSERT INTO complaints (from_user, to_user, reason) VALUES (?, ?, ?)
    ''', (from_user, to_user, reason))
    conn.commit()
    
    # Увеличиваем счётчик жалоб
    cursor.execute('UPDATE users SET complaints = complaints + 1 WHERE user_id = ?', (to_user,))
    conn.commit()
    
    # Если 3 жалобы - бан
    cursor.execute('SELECT complaints FROM users WHERE user_id = ?', (to_user,))
    complaints_count = cursor.fetchone()[0]
    if complaints_count >= 3:
        cursor.execute('UPDATE users SET is_active = 0, is_banned = 1 WHERE user_id = ?', (to_user,))
        conn.commit()
        return True  # Пользователь забанен
    return False

def count_users():
    """Сколько всего активных пользователей"""
    cursor.execute('SELECT COUNT(*) FROM users WHERE is_active = 1 AND is_banned = 0')
    return cursor.fetchone()[0]

def get_top_players(limit=10):
    """Топ игроков по рейтингу"""
    cursor.execute('''
    SELECT minecraft_nick, rating FROM users 
    WHERE is_active = 1 AND is_banned = 0 
    ORDER BY rating DESC LIMIT ?
    ''', (limit,))
    return cursor.fetchall()

def unsubscribe_user(user_id):
    """Делает пользователя неактивным (отписка от канала)"""
    cursor.execute('UPDATE users SET is_active = 0 WHERE user_id = ?', (user_id,))
    conn.commit()