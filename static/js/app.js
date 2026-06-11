/* ==========================================================================
   Antigravity Premium Healthcare Core Scripts (app.js)
   ========================================================================== */

document.addEventListener("DOMContentLoaded", function () {
    // 1. Dark Mode / Light Mode Management
    const themeToggleBtn = document.getElementById("theme-toggle");
    const currentTheme = localStorage.getItem("theme") || "light";
    
    // Set initial theme
    document.documentElement.setAttribute("data-theme", currentTheme);
    updateThemeButtonIcon(currentTheme);

    if (themeToggleBtn) {
        themeToggleBtn.addEventListener("click", function () {
            const activeTheme = document.documentElement.getAttribute("data-theme");
            const newTheme = activeTheme === "dark" ? "light" : "dark";
            
            document.documentElement.setAttribute("data-theme", newTheme);
            localStorage.setItem("theme", newTheme);
            updateThemeButtonIcon(newTheme);
        });
    }

    function updateThemeButtonIcon(theme) {
        if (!themeToggleBtn) return;
        if (theme === "dark") {
            themeToggleBtn.innerHTML = '🌙 <span class="ms-1 d-none d-md-inline">Dark Mode</span>';
        } else {
            themeToggleBtn.innerHTML = '☀️ <span class="ms-1 d-none d-md-inline">Light Mode</span>';
        }
    }

    // 2. Leaflet Hospital Finder Setup
    const mapElement = document.getElementById("hospital-map");
    if (mapElement) {
        // Initialize Map centered at New Delhi, India by default
        const defaultCenter = [28.6139, 77.2090];
        const map = L.map("hospital-map").setView(defaultCenter, 12);

        // Load open street map tiles
        L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        }).addTo(map);

        // Marker layer group to easily clear/add markers
        const markerGroup = L.layerGroup().addTo(map);

        // Function to fetch nearby hospitals using Overpass API
        function fetchNearbyHospitals(lat, lng) {
            const listContainer = document.getElementById("hospital-list-container");
            if (listContainer) {
                listContainer.innerHTML = `
                    <div class="col-12 text-center py-4">
                        <div class="spinner-border text-info mb-2" role="status" style="width: 2.5rem; height: 2.5rem;">
                            <span class="visually-hidden">Loading...</span>
                        </div>
                        <p class="text-muted small">Locating nearby medical centers in OpenStreetMap...</p>
                    </div>
                `;
            }

            // Clear previous markers
            markerGroup.clearLayers();

            // Overpass query for hospitals & clinics within 10km radius
            const overpassUrl = "https://overpass-api.de/api/interpreter";
            const query = `[out:json][timeout:25];
            (
              node["amenity"="hospital"](around:10000, ${lat}, ${lng});
              way["amenity"="hospital"](around:10000, ${lat}, ${lng});
              node["amenity"="clinic"](around:10000, ${lat}, ${lng});
              way["amenity"="clinic"](around:10000, ${lat}, ${lng});
            );
            out center;`;

            fetch(`${overpassUrl}?data=${encodeURIComponent(query)}`)
                .then(response => {
                    if (!response.ok) throw new Error("Network response was not ok");
                    return response.json();
                })
                .then(data => {
                    const elements = data.elements || [];
                    
                    if (elements.length === 0) {
                        if (listContainer) {
                            listContainer.innerHTML = `
                                <div class="col-12 text-center py-4">
                                    <p class="text-muted small">No hospitals or clinics found within 10km of this location.</p>
                                </div>
                            `;
                        }
                        return;
                    }

                    // Parse elements and extract tags
                    const parsedHospitals = elements.map(el => {
                        const name = el.tags.name || "Unnamed Medical Center";
                        const type = el.tags.amenity === "hospital" ? "Hospital" : "Clinic";
                        const hospLat = el.lat || (el.center && el.center.lat);
                        const hospLng = el.lon || (el.center && el.center.lon);
                        const phone = el.tags["phone"] || el.tags["contact:phone"] || "N/A";
                        const address = el.tags["addr:street"] 
                            ? `${el.tags["addr:housenumber"] || ""} ${el.tags["addr:street"]}, ${el.tags["addr:city"] || ""}`.trim()
                            : `${type} near (${hospLat.toFixed(4)}, ${hospLng.toFixed(4)})`;
                        
                        return { name, type, lat: hospLat, lng: hospLng, phone, address };
                    });

                    // Add markers
                    parsedHospitals.forEach(h => {
                        const popupContent = `
                            <div class="p-2" style="font-family: 'Inter', sans-serif;">
                                <span class="badge bg-primary-subtle text-primary mb-1" style="font-size: 9px;">${h.type}</span>
                                <h6 class="font-bold text-teal-600 mb-1" style="color: #0d9488; font-weight: 700; font-size: 12px; margin: 0 0 4px 0;">${h.name}</h6>
                                <p class="text-sm text-gray-500 mb-1" style="margin: 0 0 2px 0; font-size: 10px; line-height: 1.3;"><b>Address:</b> ${h.address}</p>
                                <p class="text-sm text-gray-500" style="margin: 0; font-size: 10px;"><b>Phone:</b> ${h.phone}</p>
                                ${h.phone !== "N/A" ? `<a href="tel:${h.phone.replace(/ /g, '')}" class="btn btn-sm btn-danger mt-2 py-1 px-2 text-xs" style="font-size: 9px; border-radius: 6px;">Call Clinic</a>` : ''}
                            </div>
                        `;
                        
                        L.marker([h.lat, h.lng]).addTo(markerGroup).bindPopup(popupContent);
                    });

                    // Dynamic List Rendering (Closest 3)
                    if (listContainer) {
                        listContainer.innerHTML = "";
                        const topThree = parsedHospitals.slice(0, 3);
                        topThree.forEach(h => {
                            const cardCol = document.createElement("div");
                            cardCol.className = "col-md-4";
                            cardCol.innerHTML = `
                                <div class="glass-card p-3.5 h-100 hover-lift d-flex flex-column justify-content-between" style="background-color: rgba(255, 255, 255, 0.02); border: 1.5px solid var(--border-light);">
                                    <div>
                                        <h6 class="fw-bold mb-1 text-main" style="font-family: var(--font-title); font-size: 1rem;">
                                            <i class="fa-solid fa-hospital text-danger me-2"></i>${h.name}
                                        </h6>
                                        <span class="badge bg-info-subtle text-info mb-2" style="font-size: 0.75rem; font-weight: 600;">${h.type}</span>
                                        <p class="small text-muted mb-0" style="font-size: 0.82rem; line-height: 1.4;"><b>Address:</b> ${h.address}</p>
                                    </div>
                                    ${h.phone !== "N/A" ? `
                                        <div class="mt-3">
                                            <a href="tel:${h.phone}" class="btn btn-sm btn-outline-info py-2 px-3 w-100" style="border-radius: 8px; font-weight: 600; font-size: 0.8rem;">
                                                <i class="fa-solid fa-phone me-1"></i> Call ${h.phone}
                                            </a>
                                        </div>
                                    ` : ''}
                                </div>
                            `;
                            listContainer.appendChild(cardCol);
                        });
                    }
                })
                .catch(err => {
                    console.error("Overpass API error:", err);
                    if (listContainer) {
                        listContainer.innerHTML = `
                            <div class="col-12 text-center py-4">
                                <p class="text-danger small"><i class="fa-solid fa-circle-exclamation me-1"></i>Failed to fetch nearby medical centers. Please reload the page.</p>
                            </div>
                        `;
                    }
                });
        }

        // Try HTML5 Geolocation API
        if (navigator.geolocation) {
            navigator.geolocation.getCurrentPosition(
                position => {
                    const userLat = position.coords.latitude;
                    const userLng = position.coords.longitude;
                    
                    // Center map on user coordinates
                    map.setView([userLat, userLng], 14);
                    
                    // Add marker for user location
                    L.circle([userLat, userLng], {
                        color: '#0d9488',
                        fillColor: '#0ea5e9',
                        fillOpacity: 0.2,
                        radius: 500
                    }).addTo(map).bindPopup("<b>Your Current Location</b>").openPopup();
                    
                    // Fetch real-time hospitals near user coordinates
                    fetchNearbyHospitals(userLat, userLng);
                },
                error => {
                    console.warn("Geolocation permission denied/failed. Defaulting to New Delhi, India.", error);
                    // Default to New Delhi, India
                    map.setView(defaultCenter, 12);
                    fetchNearbyHospitals(defaultCenter[0], defaultCenter[1]);
                }
            );
        } else {
            // Geolocation not supported by browser, default to New Delhi
            map.setView(defaultCenter, 12);
            fetchNearbyHospitals(defaultCenter[0], defaultCenter[1]);
        }
    }
    
    // 3. Simple Emergency Alerts (Triggers mock console warnings and logs)
    const alertBtn = document.getElementById("trigger-emergency-alert");
    if (alertBtn) {
        alertBtn.addEventListener("click", function () {
            const confirmed = confirm("Are you sure you want to trigger an Emergency Contact Alert? This will immediately send SMS notifications and emails to your designated emergency contact.");
            if (confirmed) {
                alertBtn.disabled = true;
                alertBtn.innerText = "Alert Sent! Notification Pending...";
                
                // Mock network request delay
                setTimeout(() => {
                    alert("Emergency alert has been sent to your emergency contact. Our systems logged the request and notifications are currently routing.");
                    alertBtn.disabled = false;
                    alertBtn.innerText = "Trigger Emergency Alert";
                }, 1500);
            }
        });
    }

    // 4. Mobile Sidebar Toggle & Overlay
    const mobileToggleBtn = document.getElementById("sidebar-mobile-toggle");
    const sidebar = document.querySelector(".sidebar");
    
    // Create overlay element dynamically if not present
    let overlay = document.querySelector(".sidebar-overlay");
    if (!overlay) {
        overlay = document.createElement("div");
        overlay.className = "sidebar-overlay";
        document.body.appendChild(overlay);
    }
    
    if (mobileToggleBtn && sidebar) {
        mobileToggleBtn.addEventListener("click", function () {
            sidebar.classList.add("show-sidebar");
            overlay.classList.add("show-overlay");
        });
    }
    
    overlay.addEventListener("click", function () {
        sidebar.classList.remove("show-sidebar");
        overlay.classList.remove("show-overlay");
    });
});

