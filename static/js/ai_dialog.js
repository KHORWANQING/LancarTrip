(() => {
  const shell = document.querySelector(".ai-dialog-shell");
  if (!shell) return;

  const language = "ms";
  const messageUrl = shell.dataset.messageUrl;
  const generateUrl = shell.dataset.generateUrl;
  const messages = document.getElementById("dialog-messages");
  const form = document.getElementById("dialog-form");
  const input = document.getElementById("dialog-input");
  const send = document.getElementById("dialog-send");
  const loading = document.getElementById("dialog-loading");
  const summary = document.getElementById("dialog-summary");
  let conversation = [];
  let requirements = {};
  let stylePickerShown = false;
  let awaitingDeparture = false;
  let awaitingDepartureDate = false;
  let awaitingDuration = false;

  const labels = language === "ms"
    ? {
        greeting: "Hai! Ke manakah anda ingin melancong?",
        destinationInvalid: "Sila masukkan destinasi yang sah, contohnya Pulau Pinang.",
        durationQuestion: "Berapa hari dan malam anda ingin melancong?",
        departureDateQuestion: "Pilih tarikh bertolak anda.",
        styleQuestion: "Gaya pelancongan anda adalah? Sila pilih satu atau lebih.",
        departureQuestion: "Dari mana anda akan bertolak?",
        departureInvalid: "Sila masukkan nama bandar berlepas yang sah, contohnya Ipoh.",
        departureSameDestination: "Bandar bertolak mesti berbeza daripada destinasi. Sila masukkan bandar asal anda, contohnya Kuala Lumpur.",
        durationInvalid: "Sila masukkan tempoh yang betul seperti 3 hari atau 3 hari 2 malam.",
        durationRecorded: "Tempoh perjalanan sudah dicatat. Sekarang, sila masukkan bandar berlepas, contohnya Ipoh.",
        error: "Maaf, sesuatu telah berlaku. Sila cuba lagi.",
        sending: "Menghantar...",
        chooseStyle: "Pilih gaya perjalanan",
        confirmStyle: "Sahkan pilihan",
        styles: [
          ["Santai", "Santai"],
          ["Budaya", "Budaya"],
          ["Alam Semula Jadi", "Alam Semula Jadi"],
          ["Pengembaraan", "Pengembaraan"],
          ["Keluarga", "Percutian Keluarga"],
          ["Membeli-belah", "Membeli-belah"],
          ["Jalan Bandar", "Jelajah Bandar"],
        ],
      }
    : {
        greeting: "Hi! Where would you like to travel?",
        durationQuestion: "How many days and nights would you like to travel?",
        styleQuestion: "What travel style do you prefer? You may choose more than one.",
        departureQuestion: "Which city are you departing from?",
        departureSameDestination: "The departure city must be different from the destination. Please enter your starting city, for example Kuala Lumpur.",
        error: "Sorry, something went wrong. Please try again.",
        sending: "Sending...",
        chooseStyle: "Choose your travel style",
        confirmStyle: "Confirm selection",
        styles: [
          ["Santai", "Relaxed"],
          ["Budaya", "Culture & Heritage"],
          ["Alam Semula Jadi", "Nature"],
          ["Pengembaraan", "Adventure"],
          ["Keluarga", "Family Holiday"],
          ["Membeli-belah", "Shopping"],
          ["Jalan Bandar", "City Exploration"],
        ],
      };

  const addMessage = (role, content) => {
    const bubble = document.createElement("div");
    bubble.className = `ai-dialog-message ${role}`;
    bubble.textContent = content;
    messages.appendChild(bubble);
    messages.scrollTop = messages.scrollHeight;
  };

  const extractDuration = (content) => {
    if (/^\d{4}-\d{2}-\d{2}$/.test(content.trim())) return null;
    const match = content.match(/\b(\d+)\s*(?:hari|day|days|malam|night|nights)\b/i)
      || (content.trim().match(/^\d+$/) || [null, null]);
    return match ? Number(match[1]) : null;
  };

  const hasInvalidDuration = (content) => {
    const match = content.match(/(\d+)\s*hari\b.*?(\d+)\s*malam\b/i);
    if (!match) return false;
    const days = Number(match[1]);
    const nights = Number(match[2]);
    return nights > days || days < 1 || nights < 0;
  };

  const looksLikeDate = (content) => /^\d{4}-\d{2}-\d{2}$/.test(content.trim());
  const supportedDestinations = [
    "pulau pinang", "penang", "george town", "ipoh", "langkawi", "melaka", "malacca",
    "kuala lumpur", "kl", "genting", "genting highlands", "cameron", "cameron highlands",
    "kedah", "alor setar", "perlis", "kangar", "perak", "pahang", "kuantan",
    "selangor", "subang", "negeri sembilan", "seremban", "kelantan", "kota bharu",
    "terengganu", "kuala terengganu", "johor", "johor bahru", "sabah", "kota kinabalu",
    "sarawak", "kuching",
  ];
  const isValidDestination = (content) => {
    const value = content.trim().toLocaleLowerCase("ms").replace(/\s+/g, " ");
    return supportedDestinations.some((destination) => (
      value === destination || value.includes(destination)
    ));
  };
  const isValidDeparture = (content) => {
    const value = content.trim();
    return value.length >= 2 && /\p{L}/u.test(value) && !looksLikeDate(value)
      && supportedDepartureCities.has(normalizeCity(value));
  };
  const cityAliases = new Map([
    ["penang", "pulau pinang"], ["pulau pinang", "pulau pinang"], ["george town", "pulau pinang"],
    ["kl", "kuala lumpur"], ["kuala lumpur", "kuala lumpur"],
    ["langkawi", "langkawi"], ["pulau langkawi", "langkawi"],
    ["melaka", "melaka"], ["malacca", "melaka"],
    ["genting", "genting highlands"], ["genting highlands", "genting highlands"], ["tanah tinggi genting", "genting highlands"],
    ["cameron", "cameron highlands"], ["cameron highland", "cameron highlands"], ["cameron highlands", "cameron highlands"], ["tanah tinggi cameron", "cameron highlands"],
    ["sabah", "sabah"], ["kota kinabalu", "sabah"],
    ["sarawak", "sarawak"], ["kuching", "sarawak"],
    // Accept Malaysian state names as departure input and route them through
    // the corresponding supported airport/city alias.
    ["perak", "ipoh"], ["kedah", "alor setar"], ["perlis", "kangar"],
    ["pahang", "kuantan"], ["kelantan", "kota bharu"],
    ["terengganu", "kuala terengganu"], ["negeri sembilan", "seremban"],
    ["johor", "johor bahru"], ["selangor", "subang"], ["pulau pinang", "pulau pinang"],
  ]);
  const normalizeCity = (value) => {
    const normalized = String(value || "").trim().toLocaleLowerCase("ms").replace(/\s+/g, " ");
    return cityAliases.get(normalized) || normalized;
  };
  const supportedDepartureCities = new Set([
    "kuala lumpur", "ipoh", "johor bahru", "alor setar", "kangar", "kota bharu", "kuantan",
    "melaka", "pulau pinang", "george town", "langkawi", "kota kinabalu", "sandakan",
    "tawau", "kuching", "miri", "sibu", "bintulu", "kuala terengganu", "subang",
    "seremban", "putrajaya", "klia", "klia1", "klia2",
  ].map((city) => normalizeCity(city)));

  const recordUserOnly = (content) => {
    conversation.push({ role: "user", content });
  };

  const formatLocalDate = (value) => {
    const year = value.getFullYear();
    const month = String(value.getMonth() + 1).padStart(2, "0");
    const day = String(value.getDate()).padStart(2, "0");
    return `${year}-${month}-${day}`;
  };

  const askForDeparture = () => {
    if (awaitingDeparture) return;
    awaitingDeparture = true;
    input.type = "text";
    input.removeAttribute("min");
    input.placeholder = "Contoh: Pulau Pinang";
    addMessage("assistant", labels.departureQuestion);
    form.hidden = false;
    input.focus();
  };

  const askForDuration = () => {
    if (awaitingDuration) return;
    awaitingDuration = true;
    input.type = "text";
    input.removeAttribute("min");
    input.placeholder = "Contoh: 3 hari 2 malam";
    addMessage("assistant", labels.durationQuestion);
    form.hidden = false;
    input.focus();
  };

  const askForDepartureDate = () => {
    if (awaitingDepartureDate) return;
    awaitingDepartureDate = true;
    input.type = "date";
    const tomorrow = new Date();
    tomorrow.setDate(tomorrow.getDate() + 1);
    input.min = formatLocalDate(tomorrow);
    input.placeholder = "Pilih tarikh bertolak";
    addMessage("assistant", labels.departureDateQuestion);
    form.hidden = false;
    input.focus();
  };

  const nextStep = () => {
    if (!requirements.destination) return "destination";
    if (!requirements.departure) return "departure";
    if (!requirements.duration) return "duration";
    if (!requirements.departure_date) return "departureDate";
    if (!requirements.travel_styles?.length) return "style";
    return "complete";
  };

  const showStylePicker = (reset = false) => {
    if (reset) {
      const previousPicker = messages.querySelector(".dialog-style-picker");
      if (previousPicker) previousPicker.remove();
      stylePickerShown = false;
    }
    if (stylePickerShown) return;
    stylePickerShown = true;
    const picker = document.createElement("div");
    picker.className = "dialog-style-picker";
    picker.setAttribute("aria-label", labels.chooseStyle);
    labels.styles.forEach(([value, labelText]) => {
      const label = document.createElement("label");
      label.className = "selection-card";
      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.value = value;
      label.append(checkbox, document.createTextNode(` ${labelText}`));
      picker.appendChild(label);
    });
    const button = document.createElement("button");
    button.className = "btn btn-primary mt-3";
    button.type = "button";
    button.textContent = labels.confirmStyle;
    button.addEventListener("click", () => {
      const selected = [...picker.querySelectorAll("input:checked")].map((item) => item.value);
      if (!selected.length) return;
      picker.remove();
      addMessage("user", selected
        .map((value) => labels.styles.find(([style]) => style === value)?.[1] || value)
        .join(", "));
      // The style choices are already validated by this fixed picker. Do not
      // make a second Gemini request just to echo them back; the extra call
      // can fail even though destination and duration were collected.
      requirements = {
        ...requirements,
        travel_styles: selected,
        travel_style: selected[0],
      };
      showSummary();
    });
    picker.appendChild(button);
    messages.appendChild(picker);
    messages.scrollTop = messages.scrollHeight;
    form.hidden = true;
  };

  const showSummary = () => {
    document.getElementById("summary-destination").textContent = requirements.destination || "";
    document.getElementById("summary-duration").textContent = requirements.duration
      ? `${requirements.duration} ${language === "ms" ? "hari" : "days"}`
      : "";
    document.getElementById("summary-departure-date").textContent = requirements.departure_date || "";
    document.getElementById("summary-return-date").textContent = requirements.return_date || "";
    document.getElementById("summary-style").textContent = (requirements.travel_styles || [])
      .map((value) => labels.styles.find(([style]) => style === value)?.[1] || value)
      .join(", ");
    const depRow = document.getElementById("summary-departure");
    if (depRow) depRow.textContent = requirements.departure || "Kuala Lumpur";
    summary.hidden = false;
    form.hidden = true;
  };

  const readJsonResponse = async (response) => {
    const contentType = response.headers.get("content-type") || "";
    if (!contentType.includes("application/json")) throw new Error(labels.error);
    return response.json();
  };

  async function sendMessage(content, selectedStyles = []) {
    conversation.push({ role: "user", content });
    send.disabled = true;
    loading.hidden = false;
    try {
      const response = await fetch(messageUrl, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ conversation, language, selected_styles: selectedStyles }),
      });
      const result = await readJsonResponse(response);
      if (!response.ok) throw new Error(result.error || labels.error);
      conversation.push({ role: "assistant", content: result.message });
      // Keep fields that were already captured locally authoritative. The
      // provider sees the departure city and can otherwise mistake it for the
      // destination when processing the duration message.
      // Gaya mesti dipilih melalui picker. Jangan biarkan provider mengisi
      // travel_styles lebih awal sehingga pilihan gaya tidak dipaparkan.
      requirements = {
        ...result,
        ...requirements,
        travel_styles: requirements.travel_styles || [],
      };
      const step = nextStep();
      if (step === "destination" && result.message) {
        addMessage("assistant", result.message);
      }
      if (step === "departure") {
        askForDeparture();
      } else if (step === "duration") {
        askForDuration();
      } else if (step === "departureDate") {
        askForDepartureDate();
      } else if (step === "style") {
        addMessage("assistant", labels.styleQuestion);
        showStylePicker();
      } else {
        form.hidden = false;
      }
    } catch (error) {
      addMessage("assistant", error.message || labels.error);
      if (selectedStyles.length) showStylePicker();
    } finally {
      loading.hidden = true;
      send.disabled = false;
      if (!form.hidden) input.focus();
    }
  }

  addMessage("assistant", labels.greeting);
  conversation.push({ role: "assistant", content: labels.greeting });
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    if (input.value.trim()) {
      const content = input.value.trim();
      input.value = "";
      addMessage("user", content);
      if (awaitingDuration) {
        recordUserOnly(content);
        const duration = extractDuration(content);
        if (hasInvalidDuration(content)) {
          addMessage("assistant", labels.durationInvalid);
          return;
        }
        if (!duration && content && !looksLikeDate(content)) {
          requirements = {...requirements, departure: content};
          addMessage("assistant", labels.durationQuestion);
          return;
        }
        if (!duration) {
          addMessage("assistant", labels.durationInvalid);
          return;
        }
        awaitingDuration = false;
        requirements = {...requirements, duration};
        const step = nextStep();
        if (step === "departureDate") askForDepartureDate();
        else if (step === "style") {
          addMessage("assistant", labels.styleQuestion);
          showStylePicker();
        }
      } else if (awaitingDepartureDate) {
        awaitingDepartureDate = false;
        const parsedDate = new Date(`${content}T00:00:00`);
        if (!/^\d{4}-\d{2}-\d{2}$/.test(content) || Number.isNaN(parsedDate.getTime())) {
          addMessage("assistant", labels.departureDateQuestion);
          awaitingDepartureDate = true;
          return;
        }
        const returnDate = new Date(parsedDate);
        returnDate.setDate(returnDate.getDate() + Number(requirements.duration || 1) - 1);
        requirements = {
          ...requirements,
          departure_date: content,
          return_date: formatLocalDate(returnDate),
        };
        conversation.push({ role: "user", content });
        if (nextStep() === "style") {
          addMessage("assistant", labels.styleQuestion);
          showStylePicker();
        }
      } else if (awaitingDeparture) {
        recordUserOnly(content);
        const duration = extractDuration(content);
        if (duration) {
          requirements = {...requirements, duration};
          addMessage("assistant", labels.durationRecorded);
          return;
        }
        if (!isValidDeparture(content)) {
          addMessage("assistant", labels.departureInvalid);
          return;
        }
        if (normalizeCity(content) === normalizeCity(requirements.destination)) {
          addMessage("assistant", labels.departureSameDestination);
          return;
        }
        awaitingDeparture = false;
        requirements = {...requirements, departure: content};
        const step = nextStep();
        if (step === "duration") askForDuration();
        else if (step === "departureDate") askForDepartureDate();
        else if (step === "style") {
          addMessage("assistant", labels.styleQuestion);
          showStylePicker();
        }
      } else {
        if (!requirements.destination && !isValidDestination(content)) {
          addMessage("assistant", labels.destinationInvalid);
          return;
        }
        sendMessage(content);
      }
    }
  });
  document.getElementById("dialog-confirm").addEventListener("click", async () => {
    const button = document.getElementById("dialog-confirm");
    button.disabled = true;
    button.textContent = labels.sending;
    try {
      const response = await fetch(generateUrl, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(requirements),
      });
      const result = await readJsonResponse(response);
      if (!response.ok || !result.redirect_url) throw new Error(result.error || labels.error);
      window.location.href = result.redirect_url;
    } catch (error) {
      addMessage("assistant", error.message || labels.error);
      button.disabled = false;
      button.textContent = labels.confirm || "Teruskan ke itinerari";
      requirements = { ...requirements, travel_styles: [], travel_style: null };
      summary.hidden = true;
      showStylePicker(true);
    }
  });
})();
