from typing import Tuple

# type aliases

# these tuples describe the shape of the rows returned for the database
CPA_ROW = Tuple[int, str, str]
# (id, name, email)
ASSISTANT_ROW = Tuple[int, str, str]
# (id, name, email)
CLIENT_ROW = Tuple[int, str, str, float, bool, int]
# (id, name, address, income, materials_provided, cpa_id)
TAX_RETURN_ROW = Tuple[int, int, bool, str, bool, int, int]
# (id, client_id, filed, filed_timestamp, checked_by_cpa, filed_by_cpa_id, filed_by_assistant_id)

# CREATE TABLE statements

#creates the cpas tables if it doesn't exist already
CREATE_CPAS = """
CREATE TABLE IF NOT EXISTS cpas (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT
);
"""
# creates the assistants tables
CREATE_ASSISTANTS = """
CREATE TABLE IF NOT EXISTS assistants (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT
);
"""

# creates the clients table
CREATE_CLIENTS = """
CREATE TABLE IF NOT EXISTS clients (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    address TEXT,
    income INTEGER,
    materials_provided BOOLEAN NOT NULL DEFAULT FALSE,
    cpa_id INTEGER NOT NULL REFERENCES cpas(id)
);
"""

# creates the tax_returns table
CREATE_TAX_RETURNS = """
CREATE TABLE IF NOT EXISTS tax_returns (
    id SERIAL PRIMARY KEY,
    client_id INTEGER UNIQUE NOT NULL REFERENCES clients(id),
    filed BOOLEAN NOT NULL DEFAULT FALSE,
    filed_timestamp TIMESTAMPTZ,
    checked_by_cpa BOOLEAN NOT NULL DEFAULT FALSE,
    filed_by_cpa_id INTEGER REFERENCES cpas(id),
    filed_by_assistant_id INTEGER REFERENCES assistants(id)
);
"""


def create_tables(connection):
 # this creates the tables for the database
    with connection:
        with connection.cursor() as cursor:
            cursor.execute(CREATE_CPAS)
            cursor.execute(CREATE_ASSISTANTS)
            cursor.execute(CREATE_CLIENTS)
            cursor.execute(CREATE_TAX_RETURNS)


# CPA queries & helpers

# inserts a new CPA into the cpas table and returns a new CPA id
def insert_cpa(connection, name: str, email: str):
    query = "INSERT INTO cpas (name, email) VALUES (%s, %s) RETURNING id;"
    with connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (name, email))
            cpa_id = cursor.fetchone()[0]
            return cpa_id

# look ups a single CPA row by its id
# returns a tuple or None if not found
def get_cpa_by_id(connection, cpa_id: int):
    query = "SELECT id, name, email FROM cpas WHERE id = %s;"
    with connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (cpa_id,))
            return cursor.fetchone()


# Assistant queries & helpers

# inserts a new assistant into the assistants table and returns its id
def insert_assistant(connection, name: str, email: str):
    query = "INSERT INTO assistants (name, email) VALUES (%s, %s) RETURNING id;"
    with connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (name, email))
            assistant_id = cursor.fetchone()[0]
            return assistant_id

# looks up assistants by id
def get_assistant_by_id(connection, assistant_id: int):
    query = "SELECT id, name, email FROM assistants WHERE id = %s;"
    with connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (assistant_id,))
            return cursor.fetchone()


# Client queries & helpers

# inserts a new client row and returns an new client id
def insert_client(connection, name: str, address: str, income: float, cpa_id: int):
    client_query = (
        "INSERT INTO clients (name, address, income, cpa_id) "
        "VALUES (%s, %s, %s, %s) RETURNING id;"
    )
    with connection:
        with connection.cursor() as cursor:
            cursor.execute(client_query, (name, address, income, cpa_id))
            client_id = cursor.fetchone()[0]

    # Create the default tax return row for this client
    create_tax_return_for_client(connection, client_id)

    return client_id

# return one client row by id or none if it did not exist
def get_client_by_id(connection, client_id: int):
    query = (
        "SELECT id, name, address, income, materials_provided, cpa_id "
        "FROM clients WHERE id = %s;"
    )
    with connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (client_id,))
            return cursor.fetchone()

# update the materials_provided flag (T/F) for a specific client
def update_client_materials(connection, client_id: int, provided: bool):
    """This is the function your Client.submit_materials / clear_materials will call."""
    query = "UPDATE clients SET materials_provided = %s WHERE id = %s;"
    with connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (provided, client_id))

# checks whether a client has provided materials by returning true or false
def get_client_materials_status(connection, client_id: int):
    query = "SELECT materials_provided FROM clients WHERE id = %s;"
    with connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (client_id,))
            row = cursor.fetchone()
            if row is None:
                return False
            return row[0]


# Tax return queries & helpers

# create the default tax_return row for a new client
# this makes sure every client has exactly one related tax return
def create_tax_return_for_client(connection, client_id: int):
    query = "INSERT INTO tax_returns (client_id) VALUES (%s) RETURNING id;"
    with connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (client_id,))
            return cursor.fetchone()[0]

# get the tax return for a specific client
def get_tax_return_for_client(connection, client_id: int):
    query = """
        SELECT id, client_id, filed, filed_timestamp, checked_by_cpa, filed_by_cpa_id, filed_by_assistant_id
        FROM tax_returns WHERE client_id = %s;
    """
    with connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (client_id,))
            return cursor.fetchone()

# mark a tax return as filed by CPA
# sets filed as TRUE saves a timestamp and records which CPA filed it
def mark_return_filed_by_cpa(connection, client_id: int, cpa_id: int):
    query = """
        UPDATE tax_returns SET filed = TRUE, filed_timestamp = NOW(), checked_by_cpa = TRUE, filed_by_cpa_id = %s,
        filed_by_assistant_id = NULL WHERE client_id = %s;
    """
    with connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (cpa_id, client_id))

# marks a tax return as filed by an assistant
# sets filed = TRUE and which assistant filed it
def mark_return_filed_by_assistant(connection, client_id: int, assistant_id: int):
    query = """
        UPDATE tax_returns SET filed = TRUE, filed_timestamp = NOW(), checked_by_cpa = FALSE, filed_by_cpa_id = NULL,
        filed_by_assistant_id = %s WHERE client_id = %s;
    """
    with connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (assistant_id, client_id))

# mark that a CPA has reviewed the clients return
def mark_return_checked_by_cpa(connection, client_id: int):
    query = "UPDATE tax_returns SET checked_by_cpa = TRUE WHERE client_id = %s;"
    with connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (client_id,))

# return True or False depending on whether the client return is filed
def get_return_filed_status(connection, client_id: int):
    query = "SELECT filed FROM tax_returns WHERE client_id = %s;"
    with connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (client_id,))
            row = cursor.fetchone()
            if row is None:
                return False
            return row[0]

# return True or False depending on whether the clients return has been checked by a CPA
def get_return_checked_status(connection, client_id: int):
    query = "SELECT checked_by_cpa FROM tax_returns WHERE client_id = %s;"
    with connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (client_id,))
            row = cursor.fetchone()
            if row is None:
                return False
            return row[0]
