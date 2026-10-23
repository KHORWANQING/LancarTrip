(() => {
  const MALAYSIA_BOUNDS = {
    north: 7.5,
    south: 0.8,
    west: 99.0,
    east: 120.0,
  };

  const parseCoordinate = (value) => {
    if (value === null || value === undefined) return null;
    if (typeof value !== "number" && typeof value !== "string") return null;
    if (typeof value === "string" && value.trim() === "") return null;
    const number = typeof value === "string" ? Number(value.trim()) : value;
    return Number.isFinite(number) ? number : null;
  };

  const isValidCoordinate = (latitudeValue, longitudeValue) => {
    const latitude = parseCoordinate(latitudeValue);
    const longitude = parseCoordinate(longitudeValue);
    return latitude !== null && longitude !== null
      && latitude >= -90 && latitude <= 90
      && longitude >= -180 && longitude <= 180
      && latitude >= MALAYSIA_BOUNDS.south
      && latitude <= MALAYSIA_BOUNDS.north
      && longitude >= MALAYSIA_BOUNDS.west
      && longitude <= MALAYSIA_BOUNDS.east;
  };

  const filterAndSortPoints = (allPoints) => (Array.isArray(allPoints) ? allPoints : [])
    .filter((point) => point && isValidCoordinate(point.latitude, point.longitude))
    .sort((a, b) => Number(a.day) - Number(b.day) || Number(a.sequence) - Number(b.sequence));

  const clamp = (value, minimum, maximum) => Math.min(maximum, Math.max(minimum, value));

  const distanceInMeters = (start, end) => {
    const toRadians = (value) => value * Math.PI / 180;
    const earthRadius = 6371000;
    const latitudeDelta = toRadians(end.lat() - start.lat());
    const longitudeDelta = toRadians(end.lng() - start.lng());
    const startLatitude = toRadians(start.lat());
    const endLatitude = toRadians(end.lat());
    const haversine = Math.sin(latitudeDelta / 2) ** 2
      + Math.cos(startLatitude) * Math.cos(endLatitude) * Math.sin(longitudeDelta / 2) ** 2;
    return earthRadius * 2 * Math.atan2(Math.sqrt(haversine), Math.sqrt(1 - haversine));
  };

  let initialized = false;

  const setup = () => {
    if (initialized) return;
    const panel = document.querySelector(".route-animation-panel");
    const mapElement = document.getElementById("route-map");
    if (!panel || !mapElement) return;

    const status = document.getElementById("route-map-status");
    const playButton = document.getElementById("route-play");
    const resetButton = document.getElementById("route-reset");
    let allPoints = [];
    let mapDataError = false;
    try {
      allPoints = JSON.parse(panel.dataset.mapPoints || "[]");
    } catch (error) {
      mapDataError = true;
    }
    const points = filterAndSortPoints(allPoints);

    if (!window.google || !google.maps) {
      status.textContent = "Peta Google tidak dapat dimuatkan. Sila semak kunci API.";
      playButton.disabled = true;
      resetButton.disabled = true;
      return;
    }
    initialized = true;

    const coordinates = points.map((point) => ({ lat: Number(point.latitude), lng: Number(point.longitude) }));
    const map = new google.maps.Map(mapElement, {
      // This is only a neutral viewport when no saved place has coordinates;
      // it is never saved as a TourismPlace or used as a route point.
      center: coordinates[0] || { lat: 4.2, lng: 102.2 },
      zoom: coordinates.length ? 12 : 6, mapTypeControl: true, streetViewControl: false, fullscreenControl: true,
      restriction: {
        latLngBounds: { north: 7.5, south: 0.8, west: 99.0, east: 120.0 },
        strictBounds: true,
      },
    });

    if (!points.length) {
      status.textContent = mapDataError
        ? "Data peta tidak dapat dibaca. Peta asas dipaparkan tanpa hentian."
        : "Tiada tempat dengan koordinat Malaysia yang sah. Peta asas dipaparkan tanpa hentian.";
      playButton.disabled = true;
      resetButton.disabled = true;
      return;
    }

    const bounds = new google.maps.LatLngBounds();
    coordinates.forEach((coordinate) => bounds.extend(coordinate));
    map.fitBounds(bounds, 48);

    const routeLine = new google.maps.Polyline({
      map, path: [], geodesic: true, strokeColor: "#dc6b4f", strokeOpacity: 0.9, strokeWeight: 5,
    });
    const markers = points.map((point, index) => new google.maps.Marker({
      map,
      position: coordinates[index],
      title: `Hari ${point.day}, hentian ${point.sequence}: ${point.name}`,
      label: { text: `D${point.day}-${point.sequence}`, color: "#263238", fontSize: "11px", fontWeight: "700" },
    }));
    markers.forEach((marker, index) => marker.addListener("click", () => {
      status.textContent = `Hari ${points[index].day}: ${points[index].name}`;
    }));
    const walker = new google.maps.Marker({
      map, position: coordinates[0], zIndex: 10, label: { text: "🚶", fontSize: "26px" },
    });

    if (points.length === 1) {
      status.textContent = "Hanya satu tempat mempunyai koordinat yang sah; animasi laluan tidak tersedia.";
      playButton.disabled = true;
      resetButton.disabled = true;
      return;
    }

    let routePath = [];
    let animationFrame;
    let segmentIndex = 0;
    let isAnimating = false;
    let segmentDuration = [];

    const calculateSegmentDurations = (path) => path.slice(0, -1).map((start, index) => {
      const distance = distanceInMeters(start, path[index + 1]);
      // Visual speed: approximately 600 metres per second, with sensible
      // bounds so very short and very long overview-path segments remain visible.
      return clamp(distance / 0.6, 180, 1200);
    });

    const reset = () => {
      cancelAnimationFrame(animationFrame);
      animationFrame = null;
      isAnimating = false;
      segmentIndex = 0;
      routeLine.setPath([]);
      walker.setPosition(coordinates[0]);
      status.textContent = `${points.length} hentian · ${new Set(points.map((point) => point.day)).size} hari`;
      playButton.disabled = false;
      playButton.textContent = "Mainkan laluan";
      map.panTo(coordinates[0]);
    };

    const animate = (timestamp) => {
      if (segmentIndex >= routePath.length - 1) {
        animationFrame = null;
        isAnimating = false;
        playButton.disabled = false;
        playButton.textContent = "Mainkan laluan";
        status.textContent = `${points.length} hentian · Laluan selesai`;
        return;
      }
      const start = routePath[segmentIndex];
      const end = routePath[segmentIndex + 1];
      const progress = Math.min(1, (timestamp - animate.segmentStart) / segmentDuration[segmentIndex]);
      const position = {
        lat: start.lat() + (end.lat() - start.lat()) * progress,
        lng: start.lng() + (end.lng() - start.lng()) * progress,
      };
      routeLine.setPath(routePath.slice(0, segmentIndex + 1).concat([position]));
      walker.setPosition(position);
      map.panTo(position);
      if (progress >= 1) {
        segmentIndex += 1;
        animate.segmentStart = timestamp;
      }
      if (isAnimating) animationFrame = requestAnimationFrame(animate);
    };

    const directions = new google.maps.DirectionsService();
    playButton.disabled = true;
    resetButton.disabled = true;
    const startAnimation = () => {
      if (isAnimating || !routePath.length) return;
      if (segmentIndex >= routePath.length - 1) reset();
      isAnimating = true;
      playButton.disabled = true;
      playButton.textContent = "Sedang dimainkan...";
      animate.segmentStart = performance.now();
      animationFrame = requestAnimationFrame(animate);
    };

    playButton.addEventListener("click", startAnimation);
    resetButton.addEventListener("click", reset);

    directions.route({
      origin: coordinates[0], destination: coordinates[coordinates.length - 1],
      waypoints: coordinates.slice(1, -1).map((location) => ({ location, stopover: true })),
      travelMode: google.maps.TravelMode.DRIVING,
    }, (result, statusCode) => {
      const candidatePath = result?.routes?.[0]?.overview_path || [];
      const routeStaysInMalaysia = candidatePath.length > 1 && candidatePath.every((point) => {
        const latitude = point.lat();
        const longitude = point.lng();
        return latitude >= 0.8 && latitude <= 7.5 && longitude >= 99.0 && longitude <= 120.0;
      });
      if (statusCode === "OK" && routeStaysInMalaysia) {
        routePath = candidatePath;
        segmentDuration = calculateSegmentDurations(routePath);
        map.fitBounds(bounds, 48);
        status.textContent = `${points.length} hentian · ${new Set(points.map((point) => point.day)).size} hari · Laluan sedia untuk dimainkan`;
      } else {
        // Keep the animation usable when Directions API is not enabled yet.
        // The fallback follows the saved attraction coordinates in order.
        routePath = coordinates.map((coordinate) => new google.maps.LatLng(coordinate));
        segmentDuration = calculateSegmentDurations(routePath);
        map.fitBounds(bounds, 48);
        status.textContent = `${points.length} hentian · ${new Set(points.map((point) => point.day)).size} hari · Laluan anggaran sedia untuk dimainkan`;
      }
      resetButton.disabled = false;
      reset();
    });
  };

  window.initRouteMap = setup;
  window.routeAnimationValidation = { parseCoordinate, isValidCoordinate, filterAndSortPoints };
  window.routeMapLoadFailed = () => {
    const status = document.getElementById("route-map-status");
    if (status && !initialized) {
      status.textContent = "Google Maps tidak dapat dimuatkan. Sila semak kunci API, Maps JavaScript API dan tetapan pengebilan.";
    }
  };
  window.gm_authFailure = () => {
    const status = document.getElementById("route-map-status");
    if (status) {
      status.textContent = "Google Maps tidak dapat disahkan. Semak kunci API, Maps JavaScript API, pengebilan dan HTTP referrer.";
    }
  };
  if (!document.querySelector('script[src*="maps.googleapis.com"]')) setup();
  window.setTimeout(() => {
    if (!initialized && (!window.google || !window.google.maps)) window.routeMapLoadFailed();
  }, 8000);
})();
