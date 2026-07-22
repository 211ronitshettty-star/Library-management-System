import sqlite3
import getpass

# ------------------------ DATABASE SETUP ------------------------ #

conn = sqlite3.connect("library.db")
cursor = conn.cursor()

# Users Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL
)
""")

# Books Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    genre TEXT NOT NULL,
    quantity INTEGER NOT NULL
)
""")

# Borrowed Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS borrowed (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    book_id INTEGER NOT NULL,
    date_borrowed TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    date_returned TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id),
    FOREIGN KEY(book_id) REFERENCES books(id)
)
""")

# Wishlist Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS wishlist (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    book_id INTEGER NOT NULL,
    FOREIGN KEY(user_id) REFERENCES users(id),
    FOREIGN KEY(book_id) REFERENCES books(id)
)
""")

# Queue Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS queue (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    book_id INTEGER NOT NULL,
    FOREIGN KEY(user_id) REFERENCES users(id),
    FOREIGN KEY(book_id) REFERENCES books(id)
)
""")

conn.commit()

# ------------------------ SAMPLE BOOK DATA ------------------------ #

def add_sample_books():
    books = [
        ("To Kill a Mockingbird", "Harper Lee", "Novels", 3),
        ("Dexter", "Jeff Lindsay", "Novels", 1),
        ("1984", "George Orwell", "Fictional", 2),
        ("Sapiens", "Yuval Noah Harari", "Non-Fictional", 3),
        ("IT", "Stephen King", "Horror", 1),
        ("Harry Potter", "J.K. Rowling", "Kids", 2),
        ("Naruto", "Masashi Kishimoto", "Mangas/Comics", 4),
        ("Invincible", "Robert Kirkman", "Mangas/Comics", 1),
        ("Time Magazine", "Various", "Magazines", 3),
        ("Steve Jobs", "Walter Isaacson", "Biographies", 2),
        ("Introduction to Algorithms", "Thomas H. Cormen", "Educational", 2)
    ]

    for book in books:
        cursor.execute("SELECT * FROM books WHERE title = ?", (book[0],))
        if not cursor.fetchone():
            cursor.execute("INSERT INTO books (title, author, genre, quantity) VALUES (?, ?, ?, ?)", book)

    conn.commit()

add_sample_books()

# ------------------------ USER INTERFACE FUNCTIONS ------------------------ #

def get_user_input(prompt):
    try:
        return input(prompt)
    except EOFError:
        return ""

def register():
    username = get_user_input("Enter new username: ")
    password = getpass.getpass("Enter new password: ")

    try:
        cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
        conn.commit()
        print("Registration successful!")
    except sqlite3.IntegrityError:
        print("Username already exists!")

def login():
    username = get_user_input("Enter username: ")
    password = getpass.getpass("Enter password: ")

    cursor.execute("SELECT * FROM users WHERE username = ? AND password = ?", (username, password))
    user = cursor.fetchone()

    if user:
        print(f"\nWelcome {username}!")
        user_menu(user[0])
    else:
        print("Invalid credentials!")

def admin_login():
    username = get_user_input("Enter admin username: ")
    password = getpass.getpass("Enter admin password: ")

    if username == "admin" and password == "admin123":
        print("\nWelcome Admin!")
        admin_menu()
    else:
        print("Invalid admin credentials!")

# ------------------------ USER MENU ------------------------ #

def user_menu(user_id):
    while True:
        print("\n--- User Menu ---")
        print("1. View Books")
        print("2. Borrow Book")
        print("3. Return Book")
        print("4. View Wishlist")
        print("5. Add to Wishlist")
        print("6. Remove from Wishlist")
        print("7. View Borrowing History")
        print("8. View Queue Status")
        print("9. Delete Account")
        print("0. Logout")

        choice = get_user_input("Select an option: ")

        if choice == "1":
            view_books()
        elif choice == "2":
            borrow_book(user_id)
        elif choice == "3":
            return_book(user_id)
        elif choice == "4":
            view_wishlist(user_id)
        elif choice == "5":
            add_to_wishlist(user_id)
        elif choice == "6":
            remove_from_wishlist(user_id)
        elif choice == "7":
            view_borrowing_history(user_id)
        elif choice == "8":
            view_queue_status(user_id)
        elif choice == "9":
            delete_account(user_id)
            break
        elif choice == "0":
            break
        else:
            print("Invalid option!")

# ------------------------ ADMIN MENU ------------------------ #

def admin_menu():
    while True:
        print("\n--- Admin Menu ---")
        print("1. Add Book")
        print("2. View Books by Genre")
        print("3. View Queue for All Books")
        print("4. View Borrow/Return History")
        print("0. Logout")

        choice = get_user_input("Select an option: ")

        if choice == "1":
            add_book()
        elif choice == "2":
            view_books_by_genre()
        elif choice == "3":
            view_book_queues()
        elif choice == "4":
            view_borrow_return_history()
        elif choice == "0":
            break
        else:
            print("Invalid option!")

# ------------------------ USER FUNCTIONS ------------------------ #

def view_books():
    cursor.execute("SELECT * FROM books")
    books = cursor.fetchall()

    print("\n--- Book List ---")
    for book in books:
        print(f"ID: {book[0]} | Title: {book[1]} | Author: {book[2]} | Genre: {book[3]} | Quantity: {book[4]}")

def borrow_book(user_id):
    view_books()
    book_id = get_user_input("Enter Book ID to borrow: ")

    cursor.execute("SELECT * FROM books WHERE id = ?", (book_id,))
    book = cursor.fetchone()

    if not book:
        print("Invalid Book ID!")
        return

    if book[4] > 0:
        cursor.execute("INSERT INTO borrowed (user_id, book_id) VALUES (?, ?)", (user_id, book_id))
        cursor.execute("UPDATE books SET quantity = quantity - 1 WHERE id = ?", (book_id,))
        conn.commit()
        print(f"You have borrowed '{book[1]}'")
    else:
        print("Book not available! Adding you to the queue...")
        cursor.execute("INSERT INTO queue (user_id, book_id) VALUES (?, ?)", (user_id, book_id))
        conn.commit()

def return_book(user_id):
    cursor.execute("""
        SELECT borrowed.id, books.title 
        FROM borrowed
        JOIN books ON borrowed.book_id = books.id
        WHERE borrowed.user_id = ? AND borrowed.date_returned IS NULL
    """, (user_id,))
    borrowed_books = cursor.fetchall()

    if not borrowed_books:
        print("No books to return!")
        return

    print("\n--- Borrowed Books ---")
    for record in borrowed_books:
        print(f"Borrow ID: {record[0]} | Title: {record[1]}")

    borrow_id = get_user_input("Enter Borrow ID to return: ")

    cursor.execute("SELECT * FROM borrowed WHERE id = ? AND user_id = ?", (borrow_id, user_id))
    borrow_record = cursor.fetchone()

    if borrow_record:
        cursor.execute("UPDATE borrowed SET date_returned = CURRENT_TIMESTAMP WHERE id = ?", (borrow_id,))
        cursor.execute("UPDATE books SET quantity = quantity + 1 WHERE id = ?", (borrow_record[2],))
        conn.commit()
        print("Book returned successfully!")
    else:
        print("Invalid Borrow ID!")

def view_wishlist(user_id):
    cursor.execute("""
        SELECT books.title 
        FROM wishlist
        JOIN books ON wishlist.book_id = books.id
        WHERE wishlist.user_id = ?
    """, (user_id,))
    wishlist = cursor.fetchall()

    print("\n--- Your Wishlist ---")
    for item in wishlist:
        print(f"Title: {item[0]}")

def add_to_wishlist(user_id):
    view_books()
    book_id = get_user_input("Enter Book ID to add to wishlist: ")

    cursor.execute("SELECT * FROM books WHERE id = ?", (book_id,))
    book = cursor.fetchone()

    if book:
        cursor.execute("INSERT INTO wishlist (user_id, book_id) VALUES (?, ?)", (user_id, book_id))
        conn.commit()
        print(f"'{book[1]}' added to your wishlist!")
    else:
        print("Invalid Book ID!")

def remove_from_wishlist(user_id):
    view_wishlist(user_id)
    book_title = get_user_input("Enter Book Title to remove from wishlist: ")

    cursor.execute("""
        DELETE FROM wishlist 
        WHERE user_id = ? AND book_id = (
            SELECT id FROM books WHERE title = ?
        )
    """, (user_id, book_title))
    conn.commit()
    print(f"'{book_title}' removed from your wishlist!")

def view_borrowing_history(user_id):
    cursor.execute("""
        SELECT books.title, borrowed.date_borrowed, borrowed.date_returned
        FROM borrowed
        JOIN books ON borrowed.book_id = books.id
        WHERE borrowed.user_id = ?
    """, (user_id,))
    history = cursor.fetchall()

    print("\n--- Borrowing History ---")
    for record in history:
        status = "Returned" if record[2] else "Currently Borrowed"
        print(f"Title: {record[0]} | Borrowed On: {record[1]} | Status: {status}")

def view_queue_status(user_id):
    cursor.execute("""
        SELECT books.title 
        FROM queue
        JOIN books ON queue.book_id = books.id
        WHERE queue.user_id = ?
    """, (user_id,))
    queue = cursor.fetchall()

    print("\n--- Your Queue ---")
    for item in queue:
        print(f"Title: {item[0]}")

def delete_account(user_id):
    cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
    cursor.execute("DELETE FROM borrowed WHERE user_id = ?", (user_id,))
    cursor.execute("DELETE FROM wishlist WHERE user_id = ?", (user_id,))
    cursor.execute("DELETE FROM queue WHERE user_id = ?", (user_id,))
    conn.commit()
    print("Account deleted successfully!")

# ------------------------ ADMIN FUNCTIONS ------------------------ #

def view_books_by_genre():
    genres = ["Novels", "Fictional", "Non-Fictional", "Horror", "Kids", "Mangas/Comics", "Magazines", "Biographies", "Educational"]

    print("Select Genre:")
    for idx, g in enumerate(genres, 1):
        print(f"{idx}. {g}")

    genre_choice = get_user_input("Enter genre number: ")

    try:
        genre_index = int(genre_choice) - 1
        if genre_index not in range(len(genres)):
            print("Invalid genre selection!")
            return
        genre = genres[genre_index]
    except ValueError:
        print("Invalid input!")
        return

    cursor.execute("SELECT * FROM books WHERE genre = ?", (genre,))
    books = cursor.fetchall()

    print(f"\n--- Books in Genre: {genre} ---")
    for book in books:
        print(f"Title: {book[1]} | Author: {book[2]} | Quantity: {book[4]}")

def view_book_queues():
    cursor.execute("""
        SELECT queue.book_id, books.title, users.username 
        FROM queue
        JOIN books ON queue.book_id = books.id
        JOIN users ON queue.user_id = users.id
        ORDER BY queue.book_id
    """)
    queues = cursor.fetchall()

    if queues:
        print("\n--- Queue List ---")
        for book_id, title, username in queues:
            print(f"Book: {title} | User in Queue: {username}")
    else:
        print("No users are currently in any queue.")

def view_borrow_return_history():
    cursor.execute("""
        SELECT b.title, u.username, br.date_borrowed, br.date_returned
        FROM borrowed br
        JOIN users u ON br.user_id = u.id
        JOIN books b ON br.book_id = b.id
        ORDER BY br.date_borrowed DESC
    """)

    records = cursor.fetchall()
    if records:
        print("\n--- Borrow/Return History ---")
        for title, username, borrowed, returned in records:
            status = "Returned" if returned else "Currently Borrowed"
            print(f"Book: {title} | User: {username} | Borrowed: {borrowed} | Status: {status}")
    else:
        print("No borrowing history available.")

def add_book():
    title = get_user_input("Enter book title: ")
    author = get_user_input("Enter author name: ")

    genres = ["Novels", "Fictional", "Non-Fictional", "Horror", "Kids", "Mangas/Comics", "Magazines", "Biographies", "Educational"]

    print("Select Genre:")
    for idx, g in enumerate(genres, 1):
        print(f"{idx}. {g}")

    genre_choice = get_user_input("Enter genre number: ")

    try:
        genre_index = int(genre_choice) - 1
        if genre_index not in range(len(genres)):
            print("Invalid genre selection!")
            return
        genre = genres[genre_index]
    except ValueError:
        print("Invalid input!")
        return

    try:
        quantity = int(get_user_input("Enter quantity: "))
    except ValueError:
        print("Invalid quantity!")
        return

    cursor.execute("INSERT INTO books (title, author, genre, quantity) VALUES (?, ?, ?, ?)", (title, author, genre, quantity))
    conn.commit()
    print("Book added successfully!")

# ------------------------ MAIN ------------------------ #

def main():
    print("Welcome to Library Management System!")
    while True:
        print("\n1. Register")
        print("2. User Login")
        print("3. Admin Login")
        print("0. Exit")

        choice = get_user_input("Select an option: ")

        if choice == "1":
            register()
        elif choice == "2":
            login()
        elif choice == "3":
            admin_login()
        elif choice == "0":
            print("Goodbye!")
            break
        else:
            print("Invalid option!")

if __name__ == "__main__":
    main()
