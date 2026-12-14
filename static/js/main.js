document.addEventListener("DOMContentLoaded", () => {
    // Swap From / To station fields on search forms
    const swapBtns = document.querySelectorAll("[data-swap-stations]");
    swapBtns.forEach((btn) => {
        btn.addEventListener("click", () => {
            const form = btn.closest("form");
            if (!form) return;
            const fromSelect = form.querySelector("select[name='from']");
            const toSelect = form.querySelector("select[name='to']");
            if (fromSelect && toSelect) {
                const temp = fromSelect.value;
                fromSelect.value = toSelect.value;
                toSelect.value = temp;
            }
        });
    });

    // Dynamic passenger row builder on booking page
    const paxContainer = document.getElementById("passengerRows");
    const addPaxBtn = document.getElementById("addPassengerBtn");
    const paxCountLabel = document.getElementById("paxCountDisplay");
    const subtotalDisplay = document.getElementById("subtotalDisplay");
    const finalTotalDisplay = document.getElementById("finalTotalDisplay");

    if (paxContainer && addPaxBtn) {
        const maxSeats = parseInt(paxContainer.dataset.maxSeats || "6", 10);
        const maxAllowed = Math.min(6, maxSeats);
        const perPaxFare = parseFloat(paxContainer.dataset.perPaxFare || "0");
        const convFee = parseFloat(paxContainer.dataset.convFee || "20");
        const travelClass = paxContainer.dataset.travelClass || "3A";

        const berthOptions =
            travelClass === "CC" || travelClass === "EC"
                ? `<option value="No Preference">No Preference</option>
                   <option value="WS">Window Seat (WS)</option>
                   <option value="AS">Aisle Seat (AS)</option>`
                : `<option value="No Preference">No Preference</option>
                   <option value="LB">Lower Berth (LB)</option>
                   <option value="MB">Middle Berth (MB)</option>
                   <option value="UB">Upper Berth (UB)</option>
                   <option value="SL">Side Lower (SL)</option>
                   <option value="SU">Side Upper (SU)</option>`;

        const updateFareUI = () => {
            const rows = paxContainer.querySelectorAll(".passenger-row");
            const count = rows.length;
            rows.forEach((row, idx) => {
                const badge = row.querySelector(".pax-index");
                if (badge) badge.textContent = `Passenger ${idx + 1}`;
                const removeBtn = row.querySelector(".remove-pax-btn");
                if (removeBtn) removeBtn.disabled = count === 1;
            });
            if (paxCountLabel) paxCountLabel.textContent = count;
            if (subtotalDisplay) {
                const sub = perPaxFare * count;
                subtotalDisplay.textContent = `₹${sub.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
            }
            if (finalTotalDisplay) {
                const tot = perPaxFare * count + convFee;
                finalTotalDisplay.textContent = `₹${tot.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
            }
            addPaxBtn.disabled = count >= maxAllowed;
        };

        addPaxBtn.addEventListener("click", () => {
            const count = paxContainer.querySelectorAll(".passenger-row").length;
            if (count >= maxAllowed) return;
            const row = document.createElement("div");
            row.className = "passenger-row border rounded-3 p-3 mb-3 bg-light";
            row.innerHTML = `
                <div class="d-flex justify-content-between align-items-center mb-2">
                    <span class="fw-semibold text-primary pax-index">Passenger ${count + 1}</span>
                    <button type="button" class="btn btn-sm btn-outline-danger remove-pax-btn">
                        <i class="bi bi-trash"></i> Remove
                    </button>
                </div>
                <div class="row g-2">
                    <div class="col-md-5">
                        <label class="form-label small fw-semibold">Full Name</label>
                        <input type="text" name="pax_name" class="form-control" required minlength="2" placeholder="As on Govt. ID">
                    </div>
                    <div class="col-md-2">
                        <label class="form-label small fw-semibold">Age</label>
                        <input type="number" name="pax_age" class="form-control" required min="1" max="120" value="28">
                    </div>
                    <div class="col-md-2">
                        <label class="form-label small fw-semibold">Gender</label>
                        <select name="pax_gender" class="form-select" required>
                            <option value="Male">Male</option>
                            <option value="Female">Female</option>
                            <option value="Other">Other</option>
                        </select>
                    </div>
                    <div class="col-md-3">
                        <label class="form-label small fw-semibold">Berth Preference</label>
                        <select name="pax_berth" class="form-select">${berthOptions}</select>
                    </div>
                </div>
            `;
            paxContainer.appendChild(row);
            updateFareUI();
        });

        paxContainer.addEventListener("click", (e) => {
            const btn = e.target.closest(".remove-pax-btn");
            if (!btn) return;
            const rows = paxContainer.querySelectorAll(".passenger-row");
            if (rows.length <= 1) return;
            btn.closest(".passenger-row").remove();
            updateFareUI();
        });

        updateFareUI();
    }

    // Client-side table quick filter for Admin tables
    document.querySelectorAll("[data-table-filter]").forEach((input) => {
        const targetSelector = input.dataset.tableFilter;
        const table = document.querySelector(targetSelector);
        if (!table) return;
        input.addEventListener("input", () => {
            const term = input.value.trim().toLowerCase();
            table.querySelectorAll("tbody tr").forEach((tr) => {
                const text = tr.textContent.toLowerCase();
                tr.style.display = text.includes(term) ? "" : "none";
            });
        });
    });
});
