const mobileMenu = document.querySelector(".mobile-nav");

mobileMenu.querySelectorAll("a").forEach((link) => {
  link.addEventListener("click", () => { mobileMenu.open = false; });
});
mobileMenu.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && mobileMenu.open) {
    mobileMenu.open = false;
    mobileMenu.querySelector("summary").focus();
  }
});

const form = document.querySelector(".booking-form[data-slots-url]");
if (form) {
  const { service, barber, date, time } = form.elements;
  const status = document.getElementById("slot-status");
  const originalOptions = Array.from(time.options).map((option) => option.cloneNode(true));
  let pending;

  time.setAttribute("aria-describedby", "slot-status");

  function setPlaceholder(label) {
    time.replaceChildren(new Option(label, ""));
    time.disabled = true;
  }

  async function loadTimes(selected = "") {
    pending?.abort();
    pending = undefined;

    if (!service.value || !barber.value || !date.value || !date.validity.valid) {
      setPlaceholder("Выберите услугу, мастера и дату");
      status.textContent = "";
      return;
    }

    setPlaceholder("Загружаем время…");
    status.textContent = "Проверяем свободное время.";
    const request = new AbortController();
    pending = request;
    const params = new URLSearchParams({ service: service.value, barber: barber.value, date: date.value });

    try {
      const response = await fetch(form.dataset.slotsUrl + "?" + params, { signal: request.signal });
      const data = await response.json();
      if (request.signal.aborted) return;
      if (!response.ok) {
        setPlaceholder("Время недоступно");
        status.textContent = data.error || "Не удалось загрузить время.";
        return;
      }
      if (!data.slots.length) {
        setPlaceholder("Нет свободного времени");
        status.textContent = "Выберите другую дату или другого мастера.";
        return;
      }
      setPlaceholder("Выберите время");
      for (const slot of data.slots) {
        time.add(new Option(slot.label, slot.value));
      }
      time.value = data.slots.some((slot) => slot.value === selected) ? selected : "";
      time.disabled = false;
      status.textContent = "Показано только свободное время по Москве.";
    } catch {
      if (request.signal.aborted) return;
      time.replaceChildren(...originalOptions.map((option) => option.cloneNode(true)));
      time.value = selected;
      time.disabled = false;
      status.textContent = "Доступность выбранного времени проверится при отправке.";
    }
  }

  for (const field of [service, barber, date]) {
    field.addEventListener("change", () => loadTimes());
  }
  loadTimes(time.value);
}
