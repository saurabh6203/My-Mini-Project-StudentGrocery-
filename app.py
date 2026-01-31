from flask import Flask, render_template, redirect, url_for, session, request
import pandas as pd
import os

app = Flask(__name__)
app.secret_key = "mysecret"

# Load product data
data = pd.read_csv("data.csv")


# ------- HOME PAGE -------
@app.route("/")
def index():
    products = data.to_dict(orient="records")
    return render_template("index.html", items=products)


# ------- ADD TO CART --------
@app.route("/add_to_cart/<int:item_id>")
def add_to_cart(item_id):
    item = data[data["id"] == item_id].to_dict(orient="records")[0]
    item["quantity"] = 1

    if "cart" not in session:
        session["cart"] = []

    session["cart"].append(item)
    session.modified = True
    return redirect(url_for("cart"))


# ------- CART PAGE ---------
@app.route("/cart")
def cart():
    cart = session.get("cart", [])
    total = sum(item["price"] * item["quantity"] for item in cart)
    return render_template("cart.html", cart=cart, total=total)


# ------- UPDATE QUANTITY -------
@app.route("/update_quantity/<int:item_id>", methods=["POST"])
def update_quantity(item_id):
    action = request.form.get("action")
    cart = session.get("cart", [])

    for item in cart:
        if item["id"] == item_id:
            if action == "increase":
                item["quantity"] += 1
            elif action == "decrease" and item["quantity"] > 1:
                item["quantity"] -= 1
            break

    session["cart"] = cart
    session.modified = True
    return redirect(url_for("cart"))


# -------- REMOVE FROM CART --------
@app.route("/remove_from_cart/<int:item_id>")
def remove_from_cart(item_id):
    if "cart" in session:
        cart = session["cart"]
        session["cart"] = [item for item in cart if item["id"] != item_id]
        session.modified = True
    return redirect(url_for("cart"))


# ------- CHECKOUT -------
@app.route("/checkout")
def checkout():
    cart = session.get("cart", [])
    total = sum(item["price"] * item["quantity"] for item in cart)
    return render_template("checkout.html", cart=cart, total=total)


# ------ CLEAR CART ------
@app.route("/clear_cart")
def clear_cart():
    session.pop("cart", None)
    return redirect(url_for("index"))


# -------- PLACE ORDER ------
@app.route("/place_order", methods=["POST"])
def place_order():
    name = request.form.get("name")
    email = request.form.get("email")
    phone = request.form.get("phone")
    address = request.form.get("address")

    cart = session.get("cart", [])
    total = sum(item["price"] * item["quantity"] for item in cart)

    if not cart:
        return redirect(url_for("cart"))

    filename = "orders.xlsx"

    order_data = []
    for item in cart:
        order_data.append({
            "Customer Name": name,
            "Email": email,
            "Phone": phone,
            "Address": address,
            "Item Name": item["name"],
            "Price": item["price"],
            "Quantity": item["quantity"],
            "Total Amount": total
        })

    new_df = pd.DataFrame(order_data)

    if os.path.exists(filename):
        old_df = pd.read_excel(filename)
        final_df = pd.concat([old_df, new_df], ignore_index=True)
    else:
        final_df = new_df

    final_df.to_excel(filename, index=False, engine="openpyxl")

    session.pop("cart", None)

    return render_template("order_confirmation.html", name=name, total=total)


# ---- LOAD USER DATA ------
def get_user_data():
    filename = "users.xlsx"
    if os.path.exists(filename):
        return pd.read_excel(filename)
    return pd.DataFrame()


# --- SIGNUP ------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        fname = request.form.get("fname")
        lname = request.form.get("lname")
        gender = request.form.get("gender")
        contact = request.form.get("contact")   # email OR phone
        password = request.form.get("password")

        # Validation: email OR 10-digit phone
        if not (contact.isdigit() and len(contact) == 10) and "@" not in contact:
            return render_template("signup.html", error="Enter valid email or 10 digit mobile number")

        dob = f"{request.form.get('day')}-{request.form.get('month')}-{request.form.get('year')}"

        user_data = {
            "First Name": [fname],
            "Last Name": [lname],
            "DOB": [dob],
            "Gender": [gender],
            "Contact": [contact],   # email or phone
            "Password": [password]  # plain text
        }

        new_user_df = pd.DataFrame(user_data)
        filename = "users.xlsx"

        if os.path.exists(filename):
            old_df = pd.read_excel(filename)
            old_df["Contact"] = old_df["Contact"].astype(str)

            if contact in old_df["Contact"].values:
                return render_template("signup.html", error="User already exists with this email/phone")

            final_df = pd.concat([old_df, new_user_df], ignore_index=True)
        else:
            final_df = new_user_df

        final_df.to_excel(filename, index=False, engine="openpyxl")

        return redirect(url_for("login"))

    return render_template("signup.html")


# ----- LOGIN -----
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")  # email OR phone
        password = request.form.get("password")

        users_df = get_user_data()
        users_df["Contact"] = users_df["Contact"].astype(str)

        user_match = users_df[users_df["Contact"] == username]

        if not user_match.empty:
            user = user_match.iloc[0]

            if user["Password"] == password:
                session["user"] = {
                    "username": user["Contact"],
                    "name": user["First Name"],
                    "is_authenticated": True
                }
                return redirect(url_for("index"))
            else:
                return render_template("login.html", error="Invalid username or password")

        return render_template("login.html", error="Invalid username or password")

    return render_template("login.html")


# ---- RUN APP ------
if __name__ == "__main__":
    app.run(debug=True)