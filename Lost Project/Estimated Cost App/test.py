# To run this script, you first need to install the NumPy and PyGObject libraries.
# See a guide for your operating system on how to install PyGObject.
# You can install NumPy with pip: pip install numpy

import numpy as np
import sys
import gi
import sqlite3
import os # <-- NEW: Import os module for path manipulation

# Require a specific GTK version. We'll use 3.0.
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib

def predict_fare(distance_data, price_data, new_distance):
    """
    Builds a linear regression model from a table of distances and prices,
    then predicts the fare for a new, user-provided distance.

    Args:
        distance_data (list): A list of distances for each trip.
        price_data (list): A list of corresponding prices for each trip.
        new_distance (float): The distance for which to predict the fare.

    Returns:
        tuple: A tuple containing the predicted fare and the model equation string.
    """
    # Linear regression requires at least two data points.
    if len(distance_data) < 2:
        return None, "Error calculating model: Need at least 2 data points for linear regression."

    try:
        # Use numpy.polyfit to perform a linear regression (first-degree polynomial).
        # The function returns the coefficients of the line: slope (m) and intercept (b).
        slope, intercept = np.polyfit(distance_data, price_data, 1)
        equation = f"Fare = ({slope:.2f} * Distance) + {intercept:.2f}"
        
        # Use the calculated slope and intercept to predict the fare.
        predicted_fare = (slope * new_distance) + intercept
        return predicted_fare, equation
    except Exception as e:
        return None, f"Error calculating model. Check data validity or variance: {e}"

class FarePredictorApp(Gtk.Application):

    def __init__(self):
        super().__init__(application_id="com.fare_predictor.app")
        GLib.set_application_name("Fare Predictor")
        self.window = None
        
        # Database setup: Calculate the absolute path of the script's directory
        # and join it with the database filename. This ensures the DB is always
        # saved in the same folder as this Python file, regardless of the CWD.
        script_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
        self.db_path = os.path.join(script_dir, 'fare_data.db')
        
        self.conn = None
        self.setup_database()
        
        # In-memory lists (populated from DB) used for the model calculation
        self.from_locations = []
        self.to_locations = []
        self.distances = []
        self.prices = []

    def setup_database(self):
        """Connects to the database and ensures the table exists, migrating initial data if necessary."""
        try:
            # Use the calculated absolute path here
            self.conn = sqlite3.connect(self.db_path)
            cursor = self.conn.cursor()

            # Check if the trips table exists
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='trips';")
            table_exists = cursor.fetchone()

            if not table_exists:
                # Create table
                cursor.execute("""
                    CREATE TABLE trips (
                        from_loc TEXT,
                        to_loc TEXT,
                        distance REAL,
                        price REAL
                    )
                """)
                self.conn.commit()
                # Populate with initial data
                self._migrate_initial_data(cursor)
                print("Database created and initial data loaded.")
            else:
                # Check if table is empty
                cursor.execute("SELECT COUNT(*) FROM trips")
                if cursor.fetchone()[0] == 0:
                    self._migrate_initial_data(cursor)
                    print("Existing table found, initial data loaded.")

        except sqlite3.Error as e:
            print(f"Database error during setup: {e}")
            # In a real app, you'd handle this more gracefully, but for a single script, exiting is safe.
            sys.exit(1)

    def _migrate_initial_data(self, cursor):
        """Inserts hardcoded initial data into the database."""
        data_len = len(self._initial_data["distances"])
        for i in range(data_len):
            row = (
                self._initial_data["from"][i],
                self._initial_data["to"][i],
                self._initial_data["distances"][i],
                self._initial_data["prices"][i]
            )
            cursor.execute("INSERT INTO trips (from_loc, to_loc, distance, price) VALUES (?, ?, ?, ?)", row)
        self.conn.commit()

    def fetch_all_data(self):
        """Fetches all trip data from the database and returns as four separate lists."""
        if not self.conn:
            return [], [], [], []
            
        cursor = self.conn.cursor()
        # Fetching data ordered by rowid to maintain insertion order
        cursor.execute("SELECT from_loc, to_loc, distance, price FROM trips ORDER BY rowid ASC")
        rows = cursor.fetchall()
        
        from_locations = [row[0] for row in rows]
        to_locations = [row[1] for row in rows]
        distances = [row[2] for row in rows]
        prices = [row[3] for row in rows]
        
        return from_locations, to_locations, distances, prices

    def _setup_tree_view(self):
        """Initializes the Gtk.ListStore (data model) and Gtk.TreeView (table widget)."""
        # Define the data structure: str, str, float, float -> From, To, Distance, Price
        self.data_store = Gtk.ListStore(str, str, float, float)
        self.data_treeview = Gtk.TreeView(model=self.data_store)
        self.data_treeview.get_selection().set_mode(Gtk.SelectionMode.NONE) # Data view only

        # 1. From Location Column
        renderer_from = Gtk.CellRendererText()
        column_from = Gtk.TreeViewColumn("From", renderer_from, text=0)
        self.data_treeview.append_column(column_from)
        
        # 2. To Location Column
        renderer_to = Gtk.CellRendererText()
        column_to = Gtk.TreeViewColumn("To", renderer_to, text=1)
        self.data_treeview.append_column(column_to)

        # 3. Distance Column (Index 2)
        renderer_dist = Gtk.CellRendererText()
        column_dist = Gtk.TreeViewColumn("Distance (Km)", renderer_dist, text=2)
        column_dist.set_resizable(True)
        column_dist.set_sort_column_id(2) # Allow sorting by distance
        self.data_treeview.append_column(column_dist)

        # 4. Price Column (Index 3)
        renderer_price = Gtk.CellRendererText()
        # Format the price to two decimal places and align right for currency
        renderer_price.set_property("xalign", 1.0)
        column_price = Gtk.TreeViewColumn("Price (EGP)", renderer_price)
        # Use a custom data function to handle the string formatting of the float price
        column_price.set_cell_data_func(renderer_price, self.format_price_cell)
        column_price.set_resizable(True)
        column_price.set_sort_column_id(3) # Allow sorting by price
        self.data_treeview.append_column(column_price)

    def format_price_cell(self, column, cell, model, iter, data):
        """Custom function to format the price value for the TreeView to show two decimal places."""
        price = model.get_value(iter, 3) # Column 3 is the price
        cell.set_property("text", f"{price:.2f}")

    def update_data_status(self):
        """Fetches data from DB, updates summary, and refreshes the detailed data TreeView."""
        # Fetch data from SQLite and update the in-memory lists for the model
        self.from_locations, self.to_locations, self.distances, self.prices = self.fetch_all_data()
        
        count = len(self.distances)
        
        # 1. Update Summary Label
        self.data_summary_label.set_text(
            f"Current Dataset Size: {count} trips."
        )
        
        # 2. Update the TreeView (tabular display)
        self.data_store.clear()
        
        data_iterator = zip(self.from_locations, self.to_locations, self.distances, self.prices)
        
        for f_loc, t_loc, distance, price in data_iterator:
            # Append data to the ListStore
            self.data_store.append([f_loc, t_loc, distance, price])
        
        # Scroll to the last row (if data was just added)
        if count > 0:
            last_path = Gtk.TreePath.new_from_indices([count - 1])
            self.data_treeview.scroll_to_cell(last_path, None, True, 0.5, 0.0)


    def do_activate(self):
        # Create a new application window if it doesn't exist
        if not self.window:
            self.window = Gtk.ApplicationWindow(application=self)
            self.window.set_title("Fare Predictor & Data Manager (SQLite)")
            self.window.set_default_size(600, 650) # Increased size 

            # Create a vertical box to hold the widgets
            vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=15)
            vbox.set_margin_start(25)
            vbox.set_margin_end(25)
            vbox.set_margin_top(25)
            vbox.set_margin_bottom(25)
            self.window.add(vbox)

            # --- Data Addition & View Section ---
            data_frame = Gtk.Frame(label="Manage Trip Data")
            data_vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
            data_vbox.set_border_width(10)
            data_frame.add(data_vbox)
            vbox.pack_start(data_frame, False, False, 0)
            
            # Label for summary (count and persistence status)
            self.data_summary_label = Gtk.Label()
            self.data_summary_label.set_halign(Gtk.Align.START)
            data_vbox.pack_start(self.data_summary_label, False, False, 0)
            
            # Setup and display the TreeView
            self._setup_tree_view()

            # Scrolled Window for Data Display
            scrolled_window = Gtk.ScrolledWindow()
            scrolled_window.set_vexpand(True)
            scrolled_window.set_size_request(-1, 200) # Fixed height for the table
            scrolled_window.set_shadow_type(Gtk.ShadowType.IN)
            scrolled_window.add(self.data_treeview)
            data_vbox.pack_start(scrolled_window, True, True, 5)

            # --- Data Input Grid ---
            data_grid_frame = Gtk.Frame(label="Add New Data Point")
            data_grid_frame.set_shadow_type(Gtk.ShadowType.NONE)
            data_grid_vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
            data_grid_vbox.set_border_width(5)
            data_grid_frame.add(data_grid_vbox)
            data_vbox.pack_start(data_grid_frame, False, False, 0)


            data_grid = Gtk.Grid()
            data_grid.set_column_spacing(10)
            data_grid.set_row_spacing(10)
            data_grid_vbox.pack_start(data_grid, False, False, 0)
            
            # New From Location input (Row 0)
            data_grid.attach(Gtk.Label(label="From Location:"), 0, 0, 1, 1)
            self.new_from_entry = Gtk.Entry()
            data_grid.attach(self.new_from_entry, 1, 0, 1, 1)
            
            # New To Location input (Row 1)
            data_grid.attach(Gtk.Label(label="To Location:"), 0, 1, 1, 1)
            self.new_to_entry = Gtk.Entry()
            data_grid.attach(self.new_to_entry, 1, 1, 1, 1)

            # New Distance input (Row 2)
            data_grid.attach(Gtk.Label(label="New Distance (Km):"), 0, 2, 1, 1)
            self.new_dist_entry = Gtk.Entry()
            data_grid.attach(self.new_dist_entry, 1, 2, 1, 1)
            
            # New Price input (Row 3)
            data_grid.attach(Gtk.Label(label="New Price (EGP):"), 0, 3, 1, 1)
            self.new_price_entry = Gtk.Entry()
            data_grid.attach(self.new_price_entry, 1, 3, 1, 1)
            
            # Add Data Button
            add_button = Gtk.Button(label="Add Data & Retrain Model")
            add_button.connect("clicked", self.on_add_data_clicked)
            data_grid_vbox.pack_start(add_button, False, False, 5)


            # --- Prediction Section ---
            
            separator = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
            vbox.pack_start(separator, False, False, 10)

            predict_frame = Gtk.Frame(label="Fare Prediction")
            predict_vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
            predict_vbox.set_border_width(10)
            predict_frame.add(predict_vbox)
            vbox.pack_start(predict_frame, False, False, 0)

            predict_grid = Gtk.Grid()
            predict_grid.set_column_spacing(10)
            predict_grid.set_row_spacing(10)
            predict_vbox.pack_start(predict_grid, False, False, 0)

            # Input field for distance to predict
            predict_grid.attach(Gtk.Label(label="Distance to Predict (Km):"), 0, 0, 1, 1)
            self.distance_entry = Gtk.Entry()
            predict_grid.attach(self.distance_entry, 1, 0, 1, 1)

            # Button to trigger prediction
            predict_button = Gtk.Button(label="Predict Fare")
            predict_button.connect("clicked", self.on_predict_clicked)
            predict_vbox.pack_start(predict_button, False, False, 5)
            
            # Label to display the result
            self.result_label = Gtk.Label(label="Prediction Result: --- EGP")
            self.result_label.set_halign(Gtk.Align.START)
            self.result_label.set_line_wrap(True)
            predict_vbox.pack_start(self.result_label, False, False, 0)
            
        self.update_data_status()
        self.window.show_all()

    def do_shutdown(self):
        """Closes the database connection gracefully when the application exits."""
        if self.conn:
            self.conn.close()
            print("Database connection closed.")
        super().do_shutdown()

    def on_add_data_clicked(self, widget):
        """Adds a new (From, To, Distance, Price) tuple to the DATABASE and updates status."""
        new_from = self.new_from_entry.get_text().strip()
        new_to = self.new_to_entry.get_text().strip()
        new_dist_str = self.new_dist_entry.get_text()
        new_price_str = self.new_price_entry.get_text()
        
        if not new_from or not new_to:
            self.result_label.set_text("Error: 'From Location' and 'To Location' cannot be empty.")
            return

        try:
            new_dist = float(new_dist_str)
            new_price = float(new_price_str)
            
            if new_dist <= 0 or new_price <= 0:
                 self.result_label.set_text("Error: Distance and Price must be positive values.")
                 return

            # --- INSERT data into SQLite ---
            cursor = self.conn.cursor()
            cursor.execute(
                "INSERT INTO trips (from_loc, to_loc, distance, price) VALUES (?, ?, ?, ?)", 
                (new_from, new_to, new_dist, new_price)
            )
            self.conn.commit()
            
            # Clear input fields
            self.new_from_entry.set_text("")
            self.new_to_entry.set_text("")
            self.new_dist_entry.set_text("")
            self.new_price_entry.set_text("")
            
            # Fetch and display the updated data table
            self.update_data_status()
            self.result_label.set_text(f"Successfully added: {new_from} to {new_to} ({new_dist} Km @ {new_price:.2f} EGP). Data saved permanently.")

        except ValueError:
            self.result_label.set_text("Error: Please enter valid numbers for Distance and Price.")
        except sqlite3.Error as e:
            self.result_label.set_text(f"Database error during data addition: {e}")
        except Exception as e:
            self.result_label.set_text(f"An unexpected error occurred: {e}")


    def on_predict_clicked(self, widget):
        """
        Callback function for the predict button.
        """
        try:
            user_distance = float(self.distance_entry.get_text())
            
            # Use the dynamically updated data lists (which are fetched from DB)
            predicted_price, equation = predict_fare(self.distances, self.prices, user_distance)
            
            if predicted_price is not None:
                self.result_label.set_text(
                    f"Predicted Fare: {predicted_price:.2f} EGP\n\nModel: {equation}"
                )
            else:
                self.result_label.set_text(equation)
                
        except ValueError:
            self.result_label.set_text("Error: Please enter a valid number for the distance to predict.")
        except Exception as e:
            self.result_label.set_text(f"An unexpected error occurred during prediction: {e}")

if __name__ == "__main__":
    app = FarePredictorApp()
    app.run(sys.argv)
