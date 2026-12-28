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
      && latitude >= MALAYSIA_BOUNDS.south
      && latitude <= MALAYSIA_BOUNDS.north
      && longitude >= MALAYSIA_BOUNDS.west
      && longitude <= MALAYSIA_BOUNDS.east;
  };

  const filterAndSortPoints = (allPoints) => (Array.isArray(allPoints) ? allPoints : [])
    .filter((point) => point && isValidCoordinate(point.latitude, point.longitude))
    .sort((a, b) => Number(a.day) - Number(b.day)
      || Number(a.sequence) - Number(b.sequence));

  const groupPointsByDay = (points) => {
    const days = new Map();
    points.forEach((point) => {
      if (!days.has(point.day)) days.set(point.day, []);
      days.get(point.day).push(point);
    });
    return Array.from(days, ([day, dayPoints]) => ({ day, points: dayPoints }));
  };

  const clamp = (value, minimum, maximum) => Math.min(maximum, Math.max(minimum, value));
  const MAX_OSRM_TRIES = 2;
  const WALK_GAP_METERS = 150;
  const STOP_SIZE = 34;
  const MIN_ZOOM = 11;
  const MAX_ZOOM = 15;
  const FIT_PADDING = 60;
  const PLAY_PX_PER_SEC = 150;
  const MIN_DAY_MS = 1500;
  const DAY_PAUSE_MS = 1500;
  const sleep = (milliseconds) => new Promise((resolve) => setTimeout(resolve, milliseconds));

  const metersPerPixel = (latitude, zoom) =>
    156543.03392 * Math.cos((latitude * Math.PI) / 180) / (2 ** zoom);

  const dayDurationMs = (day, zoom) => {
    if (!(day.totalLength > 0)) return MIN_DAY_MS;
    const latitude = day.path[0][0];
    const pixels = day.totalLength / metersPerPixel(latitude, zoom);
    return Math.max(MIN_DAY_MS, (pixels / PLAY_PX_PER_SEC) * 1000);
  };

  const dayStartPosition = (day) => day.totalLength > 0
    ? day.path[0]
    : [Number(day.points[0].latitude), Number(day.points[0].longitude)];

  const computeDayView = (day, map) => {
    const stops = day.points.map((point) => [Number(point.latitude), Number(point.longitude)]);
    const bounds = L.latLngBounds(day.totalLength > 0 ? stops.concat(day.path) : stops);
    const fitRaw = map.getBoundsZoom(
      bounds,
      false,
      L.point(FIT_PADDING * 2, FIT_PADDING * 2)
    );
    const fit = Number.isFinite(fitRaw) ? Math.floor(fitRaw) : MAX_ZOOM;
    return {
      center: bounds.getCenter(),
      zoom: clamp(fit, MIN_ZOOM, MAX_ZOOM),
      follow: fit < MIN_ZOOM,
    };
  };

  const getDayView = (day, map) => {
    if (day.view) return day.view;
    const view = computeDayView(day, map);
    if (day.totalLength > 0) day.view = view;
    return view;
  };

  const getDayDuration = (day, map) =>
    dayDurationMs(day, getDayView(day, map).zoom);

  const logDroppedPoints = (allPoints) => {
    const dropped = (Array.isArray(allPoints) ? allPoints : [])
      .filter((point) => !(point && isValidCoordinate(point.latitude, point.longitude)));
    if (!dropped.length) return;

    console.warn(`${dropped.length} stop(s) have no usable coordinates:`);
    console.table(dropped.map((point) => ({
      day: point.day,
      sequence: point.sequence,
      name: point.name,
      latitude: point.latitude,
      longitude: point.longitude,
    })));
  };

  let initialized = false;

  const loadLeaflet = () => new Promise((resolve, reject) => {
    if (window.L) {
      resolve();
      return;
    }

    const existing = document.querySelector('script[data-leaflet-loader="true"]');

    if (existing) {
      if (existing.dataset.loaded === "true") {
        reject(new Error("Leaflet loaded without exposing window.L"));
        return;
      }

      existing.addEventListener("load", () => {
        if (window.L) {
          resolve();
        } else {
          reject(new Error("Leaflet loaded without exposing window.L"));
        }
      }, { once: true });
      existing.addEventListener("error", reject, { once: true });
      return;
    }

    if (!document.querySelector('link[data-leaflet-css="true"]')) {
      const css = document.createElement("link");
      css.rel = "stylesheet";
      css.href = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.css";
      css.dataset.leafletCss = "true";
      document.head.appendChild(css);
    }

    const script = document.createElement("script");
    script.src = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js";
    script.dataset.leafletLoader = "true";
    script.onload = () => {
      script.dataset.loaded = "true";
      if (window.L) {
        resolve();
      } else {
        reject(new Error("Leaflet loaded without exposing window.L"));
      }
    };
    script.onerror = (error) => {
      script.remove();
      reject(error);
    };
    document.head.appendChild(script);
  });

  const setup = async () => {
    if (initialized) return;

    const panel = document.querySelector(".route-animation-panel");
    const mapElement = document.getElementById("route-map");

    if (!panel || !mapElement) return;

    const status = document.getElementById("route-map-status");
    const playButton = document.getElementById("route-play");
    const resetButton = document.getElementById("route-reset");

    if (!status || !playButton || !resetButton) return;

    let allPoints = [];
    let mapDataError = false;

    try {
      allPoints = JSON.parse(panel.dataset.mapPoints || "[]");
    } catch (error) {
      mapDataError = true;
    }

    logDroppedPoints(allPoints);
    const points = filterAndSortPoints(allPoints);
    const omittedStopCount = Array.isArray(allPoints)
      ? allPoints.length - points.length
      : 0;
    const dayGroups = groupPointsByDay(points);
    const summary = (message) => {
      const missing = omittedStopCount
        ? ` · ${omittedStopCount} hentian tanpa koordinat (tidak dipetakan)`
        : "";
      return `${points.length} hentian · ${new Set(points.map((point) => point.day)).size} hari${missing}${message ? ` · ${message}` : ""}`;
    };

    playButton.disabled = true;
    resetButton.disabled = true;
    status.textContent = "Memuatkan peta...";

    try {
      await loadLeaflet();
    } catch (error) {
      status.textContent = "Peta tidak dapat dimuatkan. Sila semak sambungan internet.";
      console.error("Leaflet loading error:", error);
      return;
    }

    if (initialized) return;
    initialized = true;

    const coordinates = points.map((point) => [
      Number(point.latitude),
      Number(point.longitude)
    ]);

    const map = L.map(mapElement, {
      minZoom: 5,
      maxBounds: [
        [MALAYSIA_BOUNDS.south, MALAYSIA_BOUNDS.west],
        [MALAYSIA_BOUNDS.north, MALAYSIA_BOUNDS.east]
      ],
      maxBoundsViscosity: 1.0,
    }).setView(
      coordinates[0] || [4.2, 102.2],
      6
    );

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors',
      maxZoom: 19,
    }).addTo(map);

    if (!points.length) {
      status.textContent = mapDataError
        ? "Data peta tidak dapat dibaca. Peta asas dipaparkan tanpa hentian."
        : `Tiada tempat dengan koordinat Malaysia yang sah. ${omittedStopCount} hentian dikekalkan dalam itinerari tetapi tidak dipetakan.`;

      return;
    }

    const routeColors = [
      "#dc6b4f",
      "#2878b5",
      "#488a54",
      "#8b62a8",
      "#d19a28",
      "#258f8b",
      "#c14f80",
    ];
    const colorForDay = (day) =>
      routeColors[(Number(day) - 1) % routeColors.length];

    const makeStopIcon = (point, dx = 0, dy = 0) => L.divIcon({
      className: "route-stop-marker-wrapper",
      html: `<span style="display:flex;align-items:center;justify-content:center;width:${STOP_SIZE}px;height:${STOP_SIZE}px;border:2px solid ${colorForDay(point.day)};border-radius:50%;background:#fff;color:${colorForDay(point.day)};font-size:10px;font-weight:700;box-shadow:0 1px 4px #0005;">D${point.day}-${point.sequence}</span>`,
      iconSize: [STOP_SIZE, STOP_SIZE],
      iconAnchor: [STOP_SIZE / 2 - dx, STOP_SIZE / 2 - dy],
    });

    points.forEach((point, index) => {
      point.offsetX = 0;
      point.offsetY = 0;
      point.marker = L.marker(coordinates[index], {
        icon: makeStopIcon(point),
        title: `Hari ${point.day}, hentian ${point.sequence}: ${point.name}`,
      });
    });

    const declutterMarkers = () => {
      const visible = points.filter((point) => map.hasLayer(point.marker));
      const placed = [];

      visible.forEach((point) => {
        const base = map.latLngToContainerPoint(point.marker.getLatLng());
        let dx = 0;
        let dy = 0;
        let step = 0;
        const collides = () => placed.some(
          (other) => Math.hypot(base.x + dx - other.x, base.y + dy - other.y) < STOP_SIZE
        );

        while (collides() && step < 40) {
          step += 1;
          const ring = Math.ceil(step / 8);
          const angle = ((step - 1) % 8) * Math.PI / 4;
          dx = Math.cos(angle) * STOP_SIZE * ring * 0.9;
          dy = Math.sin(angle) * STOP_SIZE * ring * 0.9;
        }

        placed.push({ x: base.x + dx, y: base.y + dy });

        const offsetX = Math.round(dx);
        const offsetY = Math.round(dy);
        if (point.offsetX !== offsetX || point.offsetY !== offsetY) {
          point.offsetX = offsetX;
          point.offsetY = offsetY;
          point.marker.setIcon(makeStopIcon(point, offsetX, offsetY));
        }
      });
    };

    map.on("zoomend", declutterMarkers);

    const walkerIcon = L.divIcon({
      className: "route-walker-marker-wrapper",
      html: '<div style="width:34px;height:44px;display:flex;align-items:center;justify-content:center;"><svg xmlns="http://www.w3.org/2000/svg" width="34" height="44" viewBox="0 0 34 44"><circle cx="17" cy="17" r="15" fill="#fff" stroke="#263238" stroke-width="2"/><path d="M17 9a4 4 0 1 0 0 8 4 4 0 0 0 0-8Zm-5 11h10l2 13h-4l-1-7-1 7h-4l2-13h-4Z" fill="#dc6b4f"/></svg></div>',
      iconSize: [34, 44],
      iconAnchor: [17, 42],
    });

    const walker = L.marker(coordinates[0], {
      icon: walkerIcon,
      zIndexOffset: 1000
    }).addTo(map);

    if (points.length === 1) {
      status.textContent = `Hanya satu tempat mempunyai koordinat yang sah; animasi laluan tidak tersedia. ${summary()}`;
      map.setView(coordinates[0], 13);
      return;
    }

    const routeDays = dayGroups.map((group) => ({
      ...group,
      path: group.points.length === 1
        ? [[Number(group.points[0].latitude), Number(group.points[0].longitude)]]
        : [],
      segmentLengths: [],
      totalLength: 0,
      fallback: false,
      viewState: null,
      line: L.polyline([], {
        color: colorForDay(group.day),
        opacity: 0.9,
        weight: 5,
      }).addTo(map),
    }));
    let animationFrame = null;
    let animationStart = 0;
    let isAnimating = false;
    const ACTIVE_LINE_STYLE = { opacity: 0.9, weight: 5 };
    const DONE_LINE_STYLE = { opacity: 0.25, weight: 3 };
    let canAnimate = false;
    let shownIndex = 0;
    let pauseUntil = 0;
    let lastFrameTime = null;

    const distanceInMeters = (a, b) =>
      map.distance(
        L.latLng(a[0], a[1]),
        L.latLng(b[0], b[1])
      );

    const addWalkConnectors = (day, waypoints) => {
      day.points.forEach((point, index) => {
        if (point.walkLine) {
          point.walkLine.remove();
          point.walkLine = null;
        }
        point.walkGap = 0;

        const waypoint = waypoints[index];
        const gap = Number(waypoint?.distance);
        if (!waypoint?.location || !(gap > WALK_GAP_METERS)) return;

        const [snapLongitude, snapLatitude] = waypoint.location;
        point.walkGap = Math.round(gap);
        point.walkLine = L.polyline(
          [
            [Number(point.latitude), Number(point.longitude)],
            [snapLatitude, snapLongitude],
          ],
          {
            color: colorForDay(day.day),
            weight: 3,
            opacity: 0.9,
            dashArray: "2 8",
          }
        );
      });
    };

    const fetchOsrmRoute = async (day) => {
      const coordinateString = day.points
        .map((point) => `${point.longitude},${point.latitude}`)
        .join(";");
      const url =
        `https://router.project-osrm.org/route/v1/driving/${coordinateString}?overview=full&geometries=geojson&steps=false`;

      let lastError;
      for (let attempt = 1; attempt <= MAX_OSRM_TRIES; attempt += 1) {
        try {
          const response = await fetch(url);
          if (!response.ok) {
            throw new Error(`OSRM HTTP ${response.status} for day ${day.day}`);
          }

          const data = await response.json();
          const route = data.routes?.[0];
          if (data.code !== "Ok" || !route?.geometry?.coordinates?.length) {
            throw new Error(`Day ${day.day}: ${data.message || data.code || "Route not found"}`);
          }
          if (!Array.isArray(route.legs) || route.legs.length !== day.points.length - 1) {
            throw new Error(`Day ${day.day}: OSRM returned an incomplete ordered route`);
          }
          return { route, waypoints: data.waypoints || [] };
        } catch (error) {
          lastError = error;
          if (attempt < MAX_OSRM_TRIES) await sleep(600 * attempt);
        }
      }
      throw lastError;
    };

    const loadRoadRoute = async (day) => {
      const { route, waypoints } = await fetchOsrmRoute(day);
      const path = route.geometry.coordinates.map(([longitude, latitude]) => [latitude, longitude]);
      const pathIsWithinMalaysia =
        path.length > 1
        && path.every(([latitude, longitude]) =>
          Number.isFinite(latitude)
          && Number.isFinite(longitude)
          && latitude >= MALAYSIA_BOUNDS.south
          && latitude <= MALAYSIA_BOUNDS.north
          && longitude >= MALAYSIA_BOUNDS.west
          && longitude <= MALAYSIA_BOUNDS.east
        );
      if (!pathIsWithinMalaysia) {
        throw new Error(`Day ${day.day}: route geometry is outside Malaysia bounds`);
      }

      const segmentLengths = path
        .slice(0, -1)
        .map((point, index) => distanceInMeters(point, path[index + 1]));
      const totalLength = segmentLengths.reduce((sum, length) => sum + length, 0);
      if (totalLength <= 0) throw new Error(`Day ${day.day}: route length is zero`);

      const roadLegLengths = route.legs.map((leg) => Number(leg.distance));
      if (roadLegLengths.some((length) => !Number.isFinite(length) || length < 0)) {
        throw new Error(`Day ${day.day}: OSRM returned invalid leg distances`);
      }
      day.path = path;
      day.segmentLengths = segmentLengths;
      day.totalLength = totalLength;
      day.fallback = false;
      day.line.setStyle({ dashArray: null });
      addWalkConnectors(day, waypoints);
    };

    const useStraightLines = (day) => {
      day.points.forEach((point) => {
        if (point.walkLine) point.walkLine.remove();
        point.walkLine = null;
        point.walkGap = 0;
      });
      day.path = day.points.map((point) => [Number(point.latitude), Number(point.longitude)]);
      day.segmentLengths = day.path
        .slice(0, -1)
        .map((point, index) => distanceInMeters(point, day.path[index + 1]));
      day.totalLength = day.segmentLengths.reduce((sum, length) => sum + length, 0);

      day.fallback = true;
      day.line.setStyle({ dashArray: "8 8" });
    };

    const showDayMarkers = (day) => {
      let added = false;
      day.points.forEach((point) => {
        if (!map.hasLayer(point.marker)) {
          point.marker.addTo(map);
          added = true;
        }
        if (point.walkLine && !map.hasLayer(point.walkLine)) {
          point.walkLine.addTo(map);
        }
      });
      if (added) declutterMarkers();
    };

    const hideDayMarkers = (day) => {
      day.points.forEach((point) => {
        point.marker.remove();
        if (point.walkLine) point.walkLine.remove();
      });
    };

    const zoomToDay = (day, animate = true) => {
      const view = getDayView(day, map);
      const target = view.follow ? dayStartPosition(day) : view.center;
      if (animate) {
        map.flyTo(target, view.zoom, {
          duration: Math.max(0.6, DAY_PAUSE_MS / 1000 - 0.3),
        });
      } else {
        map.setView(target, view.zoom, { animate: false });
      }
    };

    const resetPlaybackState = () => {
      shownIndex = 0;
      pauseUntil = 0;
      lastFrameTime = null;
      routeDays.forEach((day) => {
        day.viewState = null;
        day.view = null;
      });
    };

    const setDayView = (day, state) => {
      if (day.viewState === state) return;
      day.viewState = state;

      if (state === "active") {
        showDayMarkers(day);
        day.line.setStyle(ACTIVE_LINE_STYLE);
      } else if (state === "done") {
        hideDayMarkers(day);
        day.line.setStyle(DONE_LINE_STYLE);
      } else {
        hideDayMarkers(day);
        day.line.setLatLngs([]);
        day.line.setStyle(ACTIVE_LINE_STYLE);
      }
    };

    const reset = () => {
      if (animationFrame !== null) {
        cancelAnimationFrame(animationFrame);
      }

      animationFrame = null;
      isAnimating = false;

      routeDays.forEach((day) => day.line.setLatLngs([]));
      resetPlaybackState();
      routeDays.forEach((day, index) => setDayView(day, index === 0 ? "active" : "pending"));
      if (routeDays[0]) walker.setLatLng(dayStartPosition(routeDays[0]));

      playButton.disabled = !canAnimate;
      playButton.textContent = "Mainkan laluan";

      if (canAnimate) status.textContent = summary("laluan harian mengikut urutan hentian");
      if (routeDays[0]) zoomToDay(routeDays[0], true);
    };

    const positionAtDistance = (path, lengths, distance) => {
      let remaining = distance;

      for (let i = 0; i < lengths.length; i += 1) {
        const length = lengths[i];

        if (remaining <= length || i === lengths.length - 1) {
          const ratio = length === 0
            ? 1
            : clamp(remaining / length, 0, 1);

          const start = path[i];
          const end = path[i + 1];

          return {
            index: i,
            position: [
              start[0] + (end[0] - start[0]) * ratio,
              start[1] + (end[1] - start[1]) * ratio,
            ],
          };
        }

        remaining -= length;
      }

      return {
        index: path.length - 2,
        position: path[path.length - 1]
      };
    };

    const animate = (timestamp) => {
      const frameDelta = lastFrameTime === null ? 0 : timestamp - lastFrameTime;
      lastFrameTime = timestamp;

      if (timestamp < pauseUntil) {
        animationStart += frameDelta;
        if (isAnimating) animationFrame = requestAnimationFrame(animate);
        return;
      }

      const elapsed = timestamp - animationStart;
      const playbackLengths = routeDays.map((day) => getDayDuration(day, map));
      const totalPlaybackLength = playbackLengths.reduce((sum, length) => sum + length, 0);
      const progress = clamp(elapsed / totalPlaybackLength, 0, 1);
      const dayIndexAt = (distance) => {
        let remainingDistance = distance;
        for (let index = 0; index < routeDays.length - 1; index += 1) {
          if (remainingDistance >= playbackLengths[index]) {
            remainingDistance -= playbackLengths[index];
          } else {
            return index;
          }
        }
        return routeDays.length - 1;
      };

      const targetIndex = dayIndexAt(totalPlaybackLength * progress);
      if (targetIndex > shownIndex && progress < 1) {
        const finished = routeDays[shownIndex];
        if (finished.totalLength > 0) finished.line.setLatLngs(finished.path);
        if (finished.path.length) walker.setLatLng(finished.path[finished.path.length - 1]);
        setDayView(finished, "done");
        shownIndex += 1;
        zoomToDay(routeDays[shownIndex], true);
        pauseUntil = timestamp + DAY_PAUSE_MS;
        animationStart += frameDelta;
        if (isAnimating) animationFrame = requestAnimationFrame(animate);
        return;
      }

      let remaining = totalPlaybackLength * progress;
      let currentIndex = 0;

      for (let index = 0; index < routeDays.length; index += 1) {
        const day = routeDays[index];
        const playbackLength = playbackLengths[index];

        if (remaining >= playbackLength && index < routeDays.length - 1) {
          setDayView(day, "done");
          if (day.totalLength > 0) day.line.setLatLngs(day.path);
          remaining -= playbackLength;
          continue;
        }

        currentIndex = index;
        setDayView(day, "active");
        if (day.totalLength > 0) {
          const dayDistance = day.totalLength * clamp(remaining / playbackLength, 0, 1);
          const current = positionAtDistance(day.path, day.segmentLengths, dayDistance);
          const visiblePath = day.path
            .slice(0, current.index + 1)
            .concat([current.position]);
          day.line.setLatLngs(visiblePath);
          walker.setLatLng(current.position);
          if (getDayView(day, map).follow) map.panTo(current.position, { animate: false });

        } else {
          const stop = day.points[0];
          const position = [Number(stop.latitude), Number(stop.longitude)];
          walker.setLatLng(position);
        }
        break;
      }

      for (let index = currentIndex + 1; index < routeDays.length; index += 1) {
        setDayView(routeDays[index], "pending");
      }

      if (progress >= 1) {
        routeDays.forEach((day) => {
          if (day.totalLength > 0) day.line.setLatLngs(day.path);
          setDayView(day, "done");
        });
        const lastPoint = points[points.length - 1];
        walker.setLatLng([Number(lastPoint.latitude), Number(lastPoint.longitude)]);

        animationFrame = null;
        isAnimating = false;

        playButton.disabled = false;
        playButton.textContent = "Mainkan laluan";

        return;
      }

      if (isAnimating) {
        animationFrame = requestAnimationFrame(animate);
      }
    };

    const startAnimation = () => {
      if (isAnimating || !canAnimate) return;

      routeDays.forEach((day) => day.line.setLatLngs([]));
      resetPlaybackState();
      routeDays.forEach((day, index) => setDayView(day, index === 0 ? "active" : "pending"));
      walker.setLatLng(dayStartPosition(routeDays[0]));
      zoomToDay(routeDays[0], false);

      isAnimating = true;

      playButton.disabled = true;
      playButton.textContent = "Sedang dimainkan...";

      animationStart = performance.now();
      animationFrame = requestAnimationFrame(animate);
    };

    playButton.addEventListener("click", startAnimation);
    resetButton.addEventListener("click", reset);

    try {
      const routedDays = routeDays.filter((day) => day.points.length > 1);
      const results = await Promise.allSettled(routedDays.map(loadRoadRoute));
      const failedDays = [];

      results.forEach((result, index) => {
        if (result.status === "fulfilled") return;
        const day = routedDays[index];
        console.error(`Road route failed for day ${day.day}:`, result.reason);
        useStraightLines(day);
        failedDays.push(day.day);
      });

      canAnimate = routeDays.length > 1 || routeDays.some((day) => day.totalLength > 0);
      if (!canAnimate) {
        throw new Error("No day has enough mapped stops to form a route");
      }

      resetButton.disabled = false;
      playButton.disabled = false;
      routeDays.forEach((day) => {
        day.viewState = null;
        day.view = null;
      });
      routeDays.forEach((day, index) => {
        setDayView(day, index === 0 ? "active" : "pending");
      });
      if (routeDays[0]) zoomToDay(routeDays[0], false);

      const note = failedDays.length
        ? ` · Hari ${failedDays.join(", ")}: garis lurus (jalan raya tidak tersedia)`
        : "";
      status.textContent = summary("laluan harian mengikut urutan hentian" + note);

    } catch (error) {
      canAnimate = false;
      routeDays.forEach((day) => {
        day.path = [];
        day.segmentLengths = [];
        day.totalLength = 0;
        day.fallback = false;
        day.line.setLatLngs([]);
        day.points.forEach((point) => {
          if (point.walkLine) point.walkLine.remove();
          point.walkLine = null;
          point.walkGap = 0;
        });
        hideDayMarkers(day);
      });
      walker.setLatLng(coordinates[0]);

      playButton.disabled = true;
      resetButton.disabled = false;

      status.textContent = summary("laluan jalan raya harian tidak tersedia buat masa ini");

      console.error("Unable to load OSRM road route:", error);
    }
  };

  window.routeAnimationValidation = {
    parseCoordinate,
    isValidCoordinate,
    filterAndSortPoints,
    groupPointsByDay,
    metersPerPixel,
    dayDurationMs,
    computeDayView,
    getDayDuration,
    logDroppedPoints
  };

  document.addEventListener("DOMContentLoaded", setup, { once: true });

  if (document.readyState !== "loading") {
    setup();
  }
})();
