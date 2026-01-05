import database
from connections import create_connection


# classes

# model for a CPA
class CPA:
# saves the database connections and CPA's basic info
    def __init__(self, connection, cpa_id, name, email):
        self.connection = connection
        self.id = cpa_id
        self.name = name
        self.email = email

    @classmethod
# inserts a new CPA into the database and comes back with a new id
    def create(cls, connection, name, email):
        cpa_id = database.insert_cpa(connection, name, email)
        return cls(connection, cpa_id, name, email)
# builds a CPA object using that id and the given data


    @classmethod
# asks for the row using CPA id
# if nothing comes back, the id is invalid
    def get(cls, connection, cpa_id):
        row = database.get_cpa_by_id(connection, cpa_id)
        if row is None:
            raise ValueError("CPA not found.")
        return cls(connection, row[0], row[1], row[2])

# stores the DB connection and assistant info
class Assistant:
    def __init__(self, connection, assistant_id, name, email):
        self.connection = connection
        self.id = assistant_id
        self.name = name
        self.email = email

    @classmethod
# inserts a new assistant row and gets id from the database
    def create(cls, connection, name, email):
        assistant_id = database.insert_assistant(connection, name, email)
        return cls(connection, assistant_id, name, email)

    @classmethod
# asks database.py for the row with this CPA id.
    def get(cls, connection, assistant_id):
        row = database.get_assistant_by_id(connection, assistant_id)
        if row is None:
            raise ValueError("Assistant not found.")
        return cls(connection, row[0], row[1], row[2])


class Client:
# keeps the DB connection and all the client fields
    def __init__(self, connection, client_id, name, address, income, materials_provided, cpa_id):
        self.connection = connection
        self.id = client_id
        self.name = name
        self.address = address
        self.income = income
        self.materials_provided = materials_provided
        self.cpa_id = cpa_id



    @classmethod
# insert the client into the clients table and get back the new id
    def create(cls, connection, name, address, income, cpa_id):
        client_id = database.insert_client(connection, name, address, income, cpa_id)
        row = database.get_client_by_id(connection, client_id)
# row: (id, name, address, income, materials_provided, cpa_id)
# builds a Client object from that row
        return cls(connection, row[0], row[1], row[2], float(row[3]), row[4], row[5])

# loads an assistant row by id from the database
    @classmethod
# loads a client row by id from the database
    def get(cls, connection, client_id):
        row = database.get_client_by_id(connection, client_id)
        if row is None:
            raise ValueError("Client not found.")
# makes sure income is a float (handle possible None)
        return cls(connection, row[0], row[1], row[2], float(row[3]) if row[3] is not None else 0.0, row[4], row[5])

# updates the clients table: set materials_provided = TRUE
    def submit_materials(self):
        database.update_client_materials(self.connection, self.id, True)
        self.materials_provided = True

# updates the clients table: set materials_provided = FALSE
    def clear_materials(self):
        database.update_client_materials(self.connection, self.id, False)
        self.materials_provided = False

# asks the database for the latest materials_provided value
    def has_provided_materials(self):
        status = database.get_client_materials_status(self.connection, self.id)
        if status is None:
            return False
        self.materials_provided = status
        return status

# calls the TaxReturn class method to load/create the tax return row
    def get_tax_return(self):
        return TaxReturn.get_for_client(self.connection, self.id)


class TaxReturn:
# stores the DB connection and all tax_return fields on this object
    def __init__(self, connection, tax_return_id, client_id, filed, filed_timestamp, checked_by_cpa,
                 filed_by_cpa_id, filed_by_assistant_id):
        self.connection = connection
        self.id = tax_return_id
        self.client_id = client_id
        self.filed = filed
        self.filed_timestamp = filed_timestamp
        self.checked_by_cpa = checked_by_cpa
        self.filed_by_cpa_id = filed_by_cpa_id
        self.filed_by_assistant_id = filed_by_assistant_id

    @classmethod
# tries to get the existing tax_return row for this client
    def get_for_client(cls, connection, client_id):
        row = database.get_tax_return_for_client(connection, client_id)
        if row is None:
            database.create_tax_return_for_client(connection, client_id)
            row = database.get_tax_return_for_client(connection, client_id)

        # row: (id, client_id, filed, filed_timestamp, checked_by_cpa, filed_by_cpa_id, filed_by_assistant_id)
# builds a TaxReturn object from that row
        return cls(connection, row[0], row[1], row[2], row[3], row[4], row[5], row[6])

# updates the tax_returns row so it is filed and linked to this CPA
    def file_by_cpa(self, cpa):
        database.mark_return_filed_by_cpa(self.connection, self.client_id, cpa.id)
        self._refresh()

# updates the tax_returns row so it is filed and linked to this assistant
    def file_by_assistant(self, assistant):
        database.mark_return_filed_by_assistant(self.connection, self.client_id, assistant.id)
        self._refresh()

# sets checked_by_cpa = TRUE in the database for this client
    def mark_checked_by_cpa(self):
        database.mark_return_checked_by_cpa(self.connection, self.client_id)
        self._refresh()

# asks the database whether this client's return is marked filed
    def is_filed(self):
        status = database.get_return_filed_status(self.connection, self.client_id)
        if status is None:
            return False
        self.filed = status
        return status

# asks the database whether checked_by_cpa is true for this client
    def is_checked_by_cpa(self):
        status = database.get_return_checked_status(self.connection, self.client_id)
        if status is None:
            return False
        self.checked_by_cpa = status
        return status

# reloads the latest tax_return row for this client
    def _refresh(self):
        row = database.get_tax_return_for_client(self.connection, self.client_id)
        if row:
            self.id = row[0]
            self.client_id = row[1]
            self.filed = row[2]
            self.filed_timestamp = row[3]
            self.checked_by_cpa = row[4]
            self.filed_by_cpa_id = row[5]
            self.filed_by_assistant_id = row[6]


# --------- MENU / UI ---------

MENU_PROMPT = """
--- Client & Tax Return System ---

1) Add CPA
2) Add Assistant
3) Add Client
4) Mark that a client has provided materials
5) Check if a client has provided materials
6) Mark that a tax return is filed
7) Check if a tax return is filed
8) Mark that a CPA checked a return
9) Check if a CPA checked a return
10) Exit

Choose an option: """

# asks the user for CPA info and create a new CPA in the database
def add_cpa(connection):
    name = input("Enter CPA name: ")
    email = input("Enter CPA email (or leave blank): ").strip() or None
    cpa = CPA.create(connection, name, email)
    print(f"Created CPA with id {cpa.id}.")

# asks the user for assistant info and create a new assistant record
def add_assistant(connection):
    name = input("Enter assistant name: ")
    email = input("Enter assistant email (or leave blank): ").strip() or None
    assistant = Assistant.create(connection, name, email)
    print(f"Created assistant with id {assistant.id}.")

# asks for client details, make sure the CPA exists, then creates a new clients and its tax returns
def add_client(connection):
    name = input("Enter client name: ")
    address = input("Enter client address (or leave blank): ").strip() or None
    income_str = input("Enter client income: ").strip()

    try:
        income = float(income_str)
    except ValueError:
        print("Invalid income, using 0.")
        income = 0.0

    cpa_id_str = input("Enter CPA id for this client: ").strip()
    try:
        cpa_id = int(cpa_id_str)
        # will raise if not found
        CPA.get(connection, cpa_id)
    except ValueError:
        print("Invalid CPA id. Client not created.")
        return

    client = Client.create(connection, name, address, income, cpa_id)
    print(f"Created client with id {client.id}.")

# lets the user set whether a particular client has provided materials
def mark_client_materials(connection):
    client_id_str = input("Enter client id: ").strip()
    try:
        client_id = int(client_id_str)
        client = Client.get(connection, client_id)
    except ValueError:
        print("Client not found.")
        return

    answer = input("Has the client provided materials? (y/n): ").strip().lower()
    if answer == "y":
        client.submit_materials()
        print("Materials marked as provided.")
    else:
        client.clear_materials()
        print("Materials marked as NOT provided.")

# shows whether a specific client has provided their tax materials
def check_client_materials(connection):
    client_id_str = input("Enter client id: ").strip()
    try:
        client_id = int(client_id_str)
        client = Client.get(connection, client_id)
    except ValueError:
        print("Client not found.")
        return

    if client.has_provided_materials():
        print("Client HAS provided materials.")
    else:
        print("Client has NOT provided materials.")

# marks a client's tax return as filed by either a CPA or an assistant
def mark_return_filed(connection):
    client_id_str = input("Enter client id: ").strip()
    try:
        client_id = int(client_id_str)
        client = Client.get(connection, client_id)
    except ValueError:
        print("Client not found.")
        return

    tax_return = client.get_tax_return()
    who = input("Filed by (c) CPA or (a) assistant? (c/a): ").strip().lower()

# this is if its filed by the CPA
    if who == "c":
        cpa_id_str = input("Enter CPA id: ").strip()
        try:
            cpa_id = int(cpa_id_str)
            cpa = CPA.get(connection, cpa_id)
        except ValueError:
            print("CPA not found.")
            return
        tax_return.file_by_cpa(cpa)
        print("Tax return marked as filed by CPA.")
# this is if its filed by the assistant
    elif who == "a":
        assistant_id_str = input("Enter assistant id: ").strip()
        try:
            assistant_id = int(assistant_id_str)
            assistant = Assistant.get(connection, assistant_id)
        except ValueError:
            print("Assistant not found.")
            return
        tax_return.file_by_assistant(assistant)
        print("Tax return marked as filed by assistant.")
    else:
        print("Invalid choice.")

# display whether a client's tax return has been filed
def check_return_filed(connection):
    client_id_str = input("Enter client id: ").strip()
    try:
        client_id = int(client_id_str)
        client = Client.get(connection, client_id)
    except ValueError:
        print("Client not found.")
        return

    tax_return = client.get_tax_return()
    if tax_return.is_filed():
        print("Tax return IS filed.")
    else:
        print("Tax return is NOT filed.")

# mark that a CPA has reviewed a client's tax return
def mark_return_checked(connection):
    client_id_str = input("Enter client id: ").strip()
    try:
        client_id = int(client_id_str)
        client = Client.get(connection, client_id)
    except ValueError:
        print("Client not found.")
        return

    tax_return = client.get_tax_return()
    tax_return.mark_checked_by_cpa()
    print("Tax return marked as checked by CPA.")

# display whether a client's tax return has been checked by a CPA
def check_return_checked(connection):
    client_id_str = input("Enter client id: ").strip()
    try:
        client_id = int(client_id_str)
        client = Client.get(connection, client_id)
    except ValueError:
        print("Client not found.")
        return

    tax_return = client.get_tax_return()
    if tax_return.is_checked_by_cpa():
        print("Tax return HAS been checked by a CPA.")
    else:
        print("Tax return has NOT been checked by a CPA.")


MENU_OPTIONS = {
    "1": add_cpa,
    "2": add_assistant,
    "3": add_client,
    "4": mark_client_materials,
    "5": check_client_materials,
    "6": mark_return_filed,
    "7": check_return_filed,
    "8": mark_return_checked,
    "9": check_return_checked,
}

# this is the main menu loop that displays for the user
def menu():
    connection = create_connection()
    database.create_tables(connection)

    choice = ""
    while choice != "10":
        choice = input(MENU_PROMPT).strip()
        if choice == "10":
            print("Goodbye.")
            break

        action = MENU_OPTIONS.get(choice)
        if action is None:
            print("Invalid choice, try again.")
        else:
            try:
                action(connection)
            except Exception as e:
# basic safety so one bug doesn't crash the app
                print("Error:", e)


if __name__ == "__main__":
    menu()