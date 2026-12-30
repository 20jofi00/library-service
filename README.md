# Library Service API

A Django REST Framework API for managing books and borrowings. Users can register, borrow available books, view their borrowings and return books. Administrators can manage the book catalog and view all borrowings.

## Stack

Python 3.10+, Django, Django REST Framework, Simple JWT, drf-spectacular and SQLite. Dependencies are managed with [uv](https://docs.astral.sh/uv/).

## Run locally

1. Clone the repository and open its folder.
2. Install dependencies, including development tools:

   ```powershell
   uv sync
   ```

3. Copy `.env.sample` to `.env` and generate a unique Django `SECRET_KEY`:

   ```powershell
   Copy-Item .env.sample .env
   uv run python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```

   Put the generated value after `SECRET_KEY=` in `.env`. Keep `.env` private.

4. Apply migrations and create an administrator:

   ```powershell
   uv run python manage.py migrate
   uv run python manage.py createsuperuser
   ```

5. Start the server:

   ```powershell
   uv run python manage.py runserver
   ```

The server runs at `http://127.0.0.1:8000/`. This configuration is for local development.

## API documentation and authentication

- Swagger UI: `http://127.0.0.1:8000/api/schema/swagger-ui/`
- OpenAPI schema: `http://127.0.0.1:8000/api/schema/`
- Django admin: `http://127.0.0.1:8000/admin/`

Register with `POST /api/users/`, then send your email and password to `POST /api/users/token/`. Use the returned access token in the HTTP header `Authorize: Bearer <access_token>`. In Swagger, click **Authorize** and enter the token as `Bearer <access_token>`. Refresh an access token with `POST /api/users/token/refresh/`.

## Endpoints

| Method             | Endpoint                                    | Purpose                           |
| ------------------ | ------------------------------------------- | --------------------------------- |
| POST               | `/api/users/`                               | Register a user                   |
| POST               | `/api/users/token/`                         | Obtain access and refresh tokens  |
| POST               | `/api/users/token/refresh/`                 | Refresh an access token           |
| POST               | `/api/users/token/verify/`                  | Verify a token                    |
| GET, PUT, PATCH    | `/api/users/me/`                            | View or edit your profile         |
| GET                | `/api/books/`, `/api/books/<id>/`           | View the book catalog; public     |
| POST               | `/api/books/`                               | Add a book; admin only            |
| PUT, PATCH, DELETE | `/api/books/<id>/`                          | Edit or delete a book; admin only |
| GET                | `/api/borrowings/`, `/api/borrowings/<id>/` | View borrowings                   |
| POST               | `/api/borrowings/`                          | Borrow an available book          |
| POST               | `/api/borrowings/<id>/return/`              | Return a book                     |

Regular users can see and return their own borrowings. Staff users can see and return all borrowings. Books and users referenced by a borrowing are protected from deletion.

### Borrowing a book

Send a book ID and an expected return date that is not in the past:

```json
{
  "book": 1,
  "expected_return_date": "2030-01-31"
}
```

Creating a borrowing reduces the available inventory by one. Returning it records the actual return date and increases inventory by one; the same borrowing cannot be returned twice.

### Filtering borrowings

- `/api/borrowings/?is_active=true`: books not yet returned.
- `/api/borrowings/?is_active=false`: returned books.
- `/api/borrowings/?user_id=1`: filter by user ID for administrators. For regular users, this parameter is ignored and only their own records are returned.

The parameters may be combined. Invalid `is_active` values and invalid admin `user_id` values return a validation error.

## Tests and coverage

```powershell
uv run python manage.py test
uv run coverage run --source=users,books,borrowings manage.py test
uv run coverage report -m
```

The default SQLite database is convenient for local development, but it does not provide the row locking used by `select_for_update()`. Concurrent borrowing and return requests should be tested on a database with row-level locking, such as PostgreSQL.
