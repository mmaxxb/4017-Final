// ---------- Helpers ----------

const VIN_PATTERN = /^[A-HJ-NPR-Z0-9]{17}$/; // 17 chars, no I, O, or Q

function showErrors(errors) {
    const box = document.getElementById("formErrors");
    if (box) box.innerHTML = errors.join("<br>");
}

// Today's date as YYYY-MM-DD in the user's own time zone (toISOString would use UTC).
function localToday() {
    const now = new Date();
    const pad = n => String(n).padStart(2, "0");
    return now.getFullYear() + "-" + pad(now.getMonth() + 1) + "-" + pad(now.getDate());
}

// ---------- Add Car: VIN lookup + validation ----------

async function lookupVin() {
    const vinInput = document.getElementById("vin");
    const status = document.getElementById("vinStatus");
    const vin = vinInput.value.trim().toUpperCase();
    vinInput.value = vin;

    if (!VIN_PATTERN.test(vin)) {
        status.textContent = "VIN must be 17 letters/numbers (no I, O, or Q).";
        status.className = "error";
        return;
    }

    status.textContent = "Looking up VIN...";
    status.className = "";

    try {
        const url = "https://vpic.nhtsa.dot.gov/api/vehicles/DecodeVinValues/" +
            encodeURIComponent(vin) + "?format=json";
        const response = await fetch(url);
        if (!response.ok) throw new Error("Request failed");
        const data = await response.json();
        const result = data.Results[0];

        if (!result.Make) {
            status.textContent = "No vehicle found for that VIN. You can enter the info manually.";
            status.className = "error";
            return;
        }

        document.getElementById("year").value = result.ModelYear || "";
        document.getElementById("make").value = result.Make || "";
        document.getElementById("model").value = result.Model || "";
        status.textContent = "Found: " + result.ModelYear + " " + result.Make + " " + result.Model;
        status.className = "ok";
    } catch (err) {
        status.textContent = "Couldn't reach the VIN lookup service. Enter the info manually.";
        status.className = "error";
    }
}

function validateCarForm(event) {
    const errors = [];
    const vin = document.getElementById("vin").value.trim().toUpperCase();
    const make = document.getElementById("make").value.trim();
    const model = document.getElementById("model").value.trim();
    const mileage = document.getElementById("mileage").value;

    if (vin && !VIN_PATTERN.test(vin)) errors.push("VIN must be exactly 17 characters (no I, O, or Q).");
    if (!make) errors.push("Make is required.");
    if (!model) errors.push("Model is required.");
    if (mileage !== "" && Number(mileage) < 0) errors.push("Mileage can't be negative.");

    if (errors.length) {
        event.preventDefault();
        showErrors(errors);
    }
}

// ---------- Log Service: validation ----------

function validateServiceForm(event) {
    const errors = [];

    const date = document.getElementById("service_date").value;
    const mileage = document.getElementById("mileage").value;
    const type = document.getElementById("service_type").value;
    const cost = document.getElementById("cost").value;

    if (!date) errors.push("Date is required.");
    else if (date > localToday()) errors.push("Service date can't be in the future.");
    if (mileage === "") errors.push("Enter a mileage.");
    else if (Number(mileage) < 0) errors.push("Mileage can't be negative.");
    if (!type) errors.push("Pick a service type.");
    if (cost !== "" && Number(cost) < 0) errors.push("Cost can't be negative.");

    if (errors.length) {
        event.preventDefault();
        showErrors(errors);
    }
}

// ---------- Custom Maintenance Guide: validation ----------

function validateCustomForm(event) {
    const errors = [];
    const isPositiveWhole = value => /^\d+$/.test(value) && Number(value) > 0;

    document.querySelectorAll('#customForm input[name="miles"]').forEach(input => {
        const value = input.value.trim();
        if (value !== "" && !isPositiveWhole(value)) {
            const name = input.previousElementSibling.value;
            errors.push("Interval for " + name + " must be a whole number greater than 0.");
        }
    });

    const newName = document.getElementById("new_type").value.trim();
    const newMiles = document.getElementById("new_miles").value.trim();
    if (newName || newMiles) {
        const existing = Array.from(document.querySelectorAll('#customForm input[name="service_type"]'))
            .map(input => input.value.toLowerCase());
        existing.push("other");

        if (!newName || !newMiles) {
            errors.push("To add a new service, enter both a name and an interval.");
        } else if (existing.includes(newName.toLowerCase())) {
            errors.push('"' + newName + '" is already in the guide.');
        } else if (!isPositiveWhole(newMiles)) {
            errors.push("New service interval must be a whole number greater than 0.");
        }
    }

    if (errors.length) {
        event.preventDefault();
        showErrors(errors);
    }
}

// ---------- Car Details: filter, sort, total ----------

function updateHistory() {
    const table = document.getElementById("historyTable");
    const filter = document.getElementById("typeFilter").value;
    const [field, direction] = document.getElementById("sortBy").value.split("-");
    const tbody = table.querySelector("tbody");
    const rows = Array.from(tbody.querySelectorAll("tr"));

    rows.sort((a, b) => {
        const diff = Number(a.dataset[field]) - Number(b.dataset[field]);
        return direction === "asc" ? diff : -diff;
    });

    let total = 0;
    rows.forEach(row => {
        const visible = filter === "all" || row.dataset.type === filter;
        row.style.display = visible ? "" : "none";
        if (visible) total += Number(row.dataset.cost);
        tbody.appendChild(row);
    });

    document.getElementById("totalSpent").textContent =
        "$" + total.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

// ---------- Wire everything up ----------

document.addEventListener("DOMContentLoaded", () => {
    const vinButton = document.getElementById("vinLookup");
    if (vinButton) vinButton.addEventListener("click", lookupVin);

    const carForm = document.getElementById("carForm");
    if (carForm) carForm.addEventListener("submit", validateCarForm);

    const serviceForm = document.getElementById("serviceForm");
    if (serviceForm) serviceForm.addEventListener("submit", validateServiceForm);

    const customForm = document.getElementById("customForm");
    if (customForm) customForm.addEventListener("submit", validateCustomForm);

    if (document.getElementById("historyTable")) {
        document.getElementById("typeFilter").addEventListener("change", updateHistory);
        document.getElementById("sortBy").addEventListener("change", updateHistory);
        updateHistory();
    }
});
