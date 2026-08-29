// ===============================
// Smart Campus Login
// ===============================

// Store selected role
let selectedRole = "";

// ===============================
// Select Role
// ===============================
function selectRole(role, button) {

    selectedRole = role;

    // Show selected role
    document.getElementById("selected-role").textContent =
        "Selected Role: " + role;

    // Remove old selected style
    const buttons = document.querySelectorAll(".role-btn");

    buttons.forEach(function(button) {
        button.classList.remove("selected");
    });

    // Highlight selected button
    button.classList.add("selected");
}


// ===============================
// Login Form
// ===============================
document.getElementById("login-form").addEventListener("submit", async function(event) {

    // Stop page refresh
    event.preventDefault();

    // Get email and password
    const identifier = document.getElementById("identifier").value.trim();
    const password = document.getElementById("password").value.trim();

    const message = document.getElementById("message");

    // ===============================
    // Check Role
    // ===============================
    if (selectedRole === "") {

        message.textContent = "Please select Student, Faculty, or Admin.";
        message.style.color = "red";

        return;
    }

    // ===============================
    // Check Email & Password
    // ===============================
    if (identifier === "" || password === "") {

        message.textContent = "Please enter your email and password.";
        message.style.color = "red";

        return;
    }

    // Show loading message
    message.textContent = "Logging in...";
    message.style.color = "blue";


    try {

        // ===============================
        // Send Login Request to Flask
        // ===============================

        const response = await fetch("http://127.0.0.1:5000/api/login", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                identifier: identifier,
                password: password
            })
        });


        // Convert response to JSON
        const data = await response.json();


        // ===============================
        // Login Failed
        // ===============================

        if (!response.ok || data.status !== "success") {

            message.textContent =
                data.message || "Invalid email or password.";

            message.style.color = "red";

            return;
        }


        // ===============================
        // Check Selected Role
        // ===============================

        const loggedInRole = String(data.user.role).toLowerCase();

        const expectedRole = selectedRole.toLowerCase();


        if (loggedInRole !== expectedRole) {

            message.textContent =
                "Selected role does not match your account.";

            message.style.color = "red";

            return;
        }


        // ===============================
        // Login Successful
        // ===============================

        const registerText = data.user.register_number
            ? ` Register number: ${data.user.register_number}.`
            : "";

        message.textContent = "Login successful!" + registerText + " Redirecting...";
        message.style.color = "green";


        // Store logged-in user
        localStorage.setItem(
            "smartCampusUser",
            JSON.stringify(data.user)
        );


        // ===============================
        // Redirect According to Role
        // ===============================

        setTimeout(function() {

            if (loggedInRole === "student") {

                window.location.href =
                    "pages/student_dashboard.html";

            }

            else if (loggedInRole === "faculty") {

                window.location.href =
                    "pages/faculty_dashboard.html";

            }

            else if (loggedInRole === "admin") {

                window.location.href =
                    "pages/admin_dashboard.html";

            }

        }, 800);


    } catch (error) {

        console.error("Login Error:", error);

        message.textContent =
            "Cannot connect to Smart Campus server.";

        message.style.color = "red";
    }

});