function showMessage() {
    document.getElementById("msg").textContent =
        "JavaScript is working!";
}

function nextOilChange() {
    const mileage = parseInt(document.getElementById("mileage").value);
    const result = document.getElementById("oilResult");

    if (isNaN(mileage) || mileage < 0) {
        result.textContent = "Please enter a valid mileage.";
        result.style.color = "red";
        return;
    }

    result.textContent = "Your next oil change is due at " +
        (mileage + 5000).toLocaleString() + " miles.";
    result.style.color = "green";
}
