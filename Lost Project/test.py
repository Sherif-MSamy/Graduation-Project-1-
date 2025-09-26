# To run this script, you first need to install the NumPy and PyGObject libraries.
# See a guide for your operating system on how to install PyGObject.
# You can install NumPy with pip: pip install numpy

import numpy as np
import sys
import gi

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
    # Use numpy.polyfit to perform a linear regression.
    # The '1' indicates that we want a first-degree polynomial (a straight line).
    # The function returns the coefficients of the line: slope (m) and intercept (b).
    try:
        slope, intercept = np.polyfit(distance_data, price_data, 1)
        equation = f"Fare = ({slope:.2f} * Distance) + {intercept:.2f}"
        
        # Use the calculated slope and intercept to predict the fare.
        predicted_fare = (slope * new_distance) + intercept
        return predicted_fare, equation
    except Exception as e:
        return None, f"Error calculating model: {e}"

# --- Data provided by user ---
distances = [43, 40, 10, 24, 3, 10, 10, 20, 22, 28, 115, 137]
prices = [15, 21, 10, 10, 5, 6, 6, 12, 10, 15, 50, 65]

class FarePredictorApp(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="com.fare_predictor.app")
        GLib.set_application_name("Fare Predictor")
        self.window = None

    def do_activate(self):
        # Create a new application window if it doesn't exist
        if not self.window:
            self.window = Gtk.ApplicationWindow(application=self)
            self.window.set_title("Fare Predictor")
            self.window.set_default_size(400, 200)

            # Create a vertical box to hold the widgets
            vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
            vbox.set_margin_start(20)
            vbox.set_margin_end(20)
            vbox.set_margin_top(20)
            vbox.set_margin_bottom(20)
            self.window.add(vbox)

            # Add a grid for a clean layout
            grid = Gtk.Grid()
            grid.set_column_spacing(10)
            grid.set_row_spacing(10)
            vbox.pack_start(grid, False, False, 0)

            # Input field for distance
            distance_label = Gtk.Label(label="Enter Distance (Km):")
            self.distance_entry = Gtk.Entry()
            grid.attach(distance_label, 0, 0, 1, 1)
            grid.attach(self.distance_entry, 1, 0, 1, 1)

            # Button to trigger prediction
            predict_button = Gtk.Button(label="Predict Fare")
            # Connect the button's 'clicked' signal to the on_button_clicked method
            predict_button.connect("clicked", self.on_button_clicked)
            vbox.pack_start(predict_button, False, False, 0)
            
            # Label to display the result
            self.result_label = Gtk.Label(label="Predicted Fare: 0.00 EGP")
            vbox.pack_start(self.result_label, False, False, 0)
            
        self.window.show_all()

    def on_button_clicked(self, widget):
        """
        Callback function for the predict button.
        """
        try:
            user_distance = float(self.distance_entry.get_text())
            predicted_price, equation = predict_fare(distances, prices, user_distance)
            if predicted_price is not None:
                self.result_label.set_text(f"Predicted Fare: {predicted_price:.2f} EGP\n\nModel: {equation}")
            else:
                self.result_label.set_text(equation)
        except ValueError:
            self.result_label.set_text("Error: Please enter a valid number for distance.")
        except Exception as e:
            self.result_label.set_text(f"An unexpected error occurred: {e}")

if __name__ == "__main__":
    app = FarePredictorApp()
    app.run(sys.argv)
