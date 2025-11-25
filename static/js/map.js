// Enhanced GPS Location functionality
class GPSManager {
    constructor() {
        this.currentPosition = null;
        this.watchId = null;
        this.isTracking = false;
    }

    init(mapElementId, latFieldId, lngFieldId, statusElementId) {
        this.mapElement = document.getElementById(mapElementId);
        this.latField = document.getElementById(latFieldId);
        this.lngField = document.getElementById(lngFieldId);
        this.statusElement = document.getElementById(statusElementId);
        this.map = null;
        this.marker = null;
        this.accuracyCircle = null;

        console.log('🚀 GPS Manager initialized');
    }

    initMap(centerLat = -13.2543, centerLng = 34.3015) {
        if (!this.mapElement) {
            console.error('Map element not found');
            return;
        }

        // Initialize Leaflet map
        this.map = L.map(this.mapElement).setView([centerLat, centerLng], 13);

        // Add OpenStreetMap tiles
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '© OpenStreetMap contributors',
            maxZoom: 18
        }).addTo(this.map);

        // Add click event to set location manually
        this.map.on('click', (e) => {
            this.setManualLocation(e.latlng.lat, e.latlng.lng);
            this.updateStatus('Location set manually by map click', 'success');
        });

        // Add initial marker
        this.setManualLocation(centerLat, centerLng);
        
        console.log('🗺️ Map initialized');
    }

    async getCurrentLocation() {
        if (!navigator.geolocation) {
            this.updateStatus('Geolocation is not supported by your browser', 'error');
            return false;
        }

        this.updateStatus('Requesting location permission...', 'info');

        return new Promise((resolve, reject) => {
            const options = {
                enableHighAccuracy: true,
                timeout: 30000,
                maximumAge: 60000
            };

            this.watchId = navigator.geolocation.watchPosition(
                (position) => {
                    this.handlePositionSuccess(position);
                    resolve(position);
                },
                (error) => {
                    this.handlePositionError(error);
                    reject(error);
                },
                options
            );
        });
    }

    handlePositionSuccess(position) {
        const lat = position.coords.latitude;
        const lng = position.coords.longitude;
        const accuracy = position.coords.accuracy;

        this.currentPosition = { lat, lng, accuracy };
        
        // Update map and form fields
        this.updateLocationOnMap(lat, lng, accuracy);
        this.updateFormFields(lat, lng);
        
        // Stop watching if we have good accuracy
        if (accuracy < 50) {
            this.stopTracking();
            this.updateStatus(`High accuracy location acquired (±${Math.round(accuracy)}m)`, 'success');
        } else {
            this.updateStatus(`Location acquired (±${Math.round(accuracy)}m) - refining...`, 'warning');
        }

        console.log(`📍 Location updated: ${lat}, ${lng}, Accuracy: ${accuracy}m`);
    }

    handlePositionError(error) {
        let errorMessage = 'Unable to get your current location. ';
        
        switch(error.code) {
            case error.PERMISSION_DENIED:
                errorMessage = 'Location access was denied. Please allow location access in your browser settings or select location manually on the map.';
                break;
            case error.POSITION_UNAVAILABLE:
                errorMessage = 'Location information is unavailable. Please check your GPS signal or select location manually.';
                break;
            case error.TIMEOUT:
                errorMessage = 'Location request timed out. Please try again or select location manually.';
                break;
            default:
                errorMessage = 'An unknown error occurred. Please select location manually on the map.';
        }

        this.updateStatus(errorMessage, 'error');
        this.showLocationErrorAlert(errorMessage);
        
        console.error('GPS Error:', error);
    }

    updateLocationOnMap(lat, lng, accuracy = null) {
        // Remove existing marker and accuracy circle
        if (this.marker) {
            this.map.removeLayer(this.marker);
        }
        if (this.accuracyCircle) {
            this.map.removeLayer(this.accuracyCircle);
        }

        // Add accuracy circle
        if (accuracy && accuracy < 1000) {
            this.accuracyCircle = L.circle([lat, lng], {
                color: 'blue',
                fillColor: '#1e90ff',
                fillOpacity: 0.1,
                radius: accuracy
            }).addTo(this.map);
        }

        // Add or update marker
        this.marker = L.marker([lat, lng], {
            icon: L.divIcon({
                className: 'location-marker',
                html: '<div style="background-color: #dc3545; width: 20px; height: 20px; border-radius: 50%; border: 3px solid white; box-shadow: 0 2px 10px rgba(0,0,0,0.3);"></div>',
                iconSize: [26, 26],
                iconAnchor: [13, 13]
            }),
            draggable: true
        }).addTo(this.map);

        // Add drag functionality
        this.marker.on('dragend', (e) => {
            const newLat = e.target.getLatLng().lat;
            const newLng = e.target.getLatLng().lng;
            this.updateFormFields(newLat, newLng);
            this.updateStatus('Location adjusted manually by dragging marker', 'info');
        });

        // Update popup
        const popupContent = `
            <div class="text-center">
                <strong>Incident Location</strong><br>
                Lat: ${lat.toFixed(6)}<br>
                Lng: ${lng.toFixed(6)}<br>
                ${accuracy ? `Accuracy: ±${Math.round(accuracy)}m` : ''}
                <div class="mt-2">
                    <small class="text-muted">Drag marker to adjust location</small>
                </div>
            </div>
        `;
        
        this.marker.bindPopup(popupContent).openPopup();

        // Pan to location with appropriate zoom
        const zoomLevel = accuracy && accuracy < 100 ? 16 : 14;
        this.map.setView([lat, lng], zoomLevel);
    }

    setManualLocation(lat, lng) {
        this.updateLocationOnMap(lat, lng);
        this.updateFormFields(lat, lng);
    }

    updateFormFields(lat, lng) {
        if (this.latField && this.lngField) {
            this.latField.value = lat.toFixed(6);
            this.lngField.value = lng.toFixed(6);
            
            // Remove invalid class if present
            this.latField.classList.remove('is-invalid');
            this.lngField.classList.remove('is-invalid');
        }
    }

    updateStatus(message, type = 'info') {
        if (this.statusElement) {
            this.statusElement.textContent = message;
            this.statusElement.className = 'small ms-2';
            
            switch(type) {
                case 'success':
                    this.statusElement.classList.add('text-success', 'fw-bold');
                    break;
                case 'warning':
                    this.statusElement.classList.add('text-warning');
                    break;
                case 'error':
                    this.statusElement.classList.add('text-danger');
                    break;
                default:
                    this.statusElement.classList.add('text-info');
            }
        }
        console.log(`📢 GPS Status: ${message}`);
    }

    showLocationErrorAlert(message) {
        // Remove existing alerts
        const existingAlerts = document.querySelectorAll('.location-error-alert');
        existingAlerts.forEach(alert => alert.remove());

        // Create new alert
        const alertDiv = document.createElement('div');
        alertDiv.className = 'alert alert-warning alert-dismissible fade show mt-3 location-error-alert';
        alertDiv.innerHTML = `
            <strong><i class="fas fa-exclamation-triangle"></i> Location Issue</strong>
            <p class="mb-1">${message}</p>
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;

        // Insert alert before the form
        const form = document.getElementById('reportForm');
        if (form) {
            form.parentNode.insertBefore(alertDiv, form);
        }
    }

    stopTracking() {
        if (this.watchId) {
            navigator.geolocation.clearWatch(this.watchId);
            this.watchId = null;
            this.isTracking = false;
        }
    }

    destroy() {
        this.stopTracking();
        if (this.map) {
            this.map.remove();
        }
    }
}

// Global GPS manager instance
const gpsManager = new GPSManager();

// Initialize GPS functionality for report form
function initGPSForReportForm() {
    console.log('📍 Initializing GPS for report form...');
    
    gpsManager.init('map', 'latitude', 'longitude', 'locationStatus');
    gpsManager.initMap();
    
    // Add event listener for GPS button
    const gpsButton = document.getElementById('getLocation');
    if (gpsButton) {
        gpsButton.addEventListener('click', async () => {
            gpsButton.disabled = true;
            gpsButton.innerHTML = '<span class="spinner-border spinner-border-sm" role="status"></span> Getting location...';
            
            try {
                await gpsManager.getCurrentLocation();
            } catch (error) {
                console.error('GPS failed:', error);
            } finally {
                gpsButton.disabled = false;
                gpsButton.innerHTML = '<i class="fas fa-location-arrow"></i> Use Precise GPS';
            }
        });
    }
    
    // Form validation
    const form = document.getElementById('reportForm');
    if (form) {
        form.addEventListener('submit', function(e) {
            const lat = document.getElementById('latitude').value;
            const lng = document.getElementById('longitude').value;
            
            if (!lat || !lng) {
                e.preventDefault();
                alert('Please set the incident location by clicking on the map or using the GPS button.');
                document.getElementById('latitude').classList.add('is-invalid');
                document.getElementById('longitude').classList.add('is-invalid');
                return;
            }
        });
    }
    
    console.log('✅ GPS initialized for report form');
}

// Export for global use
window.gpsManager = gpsManager;
window.initGPSForReportForm = initGPSForReportForm;