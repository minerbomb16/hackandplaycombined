import React, { useMemo, useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { API_URL } from "../static";

const TYPE_LABEL = {
  phone: "Telefon",
  home: "Internet domowy",
  tv: "TV",
  device: "Urządzenie",
};

const FIELD_LABEL = {
  netflix: "Netflix",
};

const prettify = (key) =>
  FIELD_LABEL[key] || key.replace(/[_-]+/g, " ").replace(/\b\w/g, (m) => m.toUpperCase());

function formatPricePln(grosze) {
  const zl = (grosze || 0) / 100;
  return zl.toLocaleString("pl-PL", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

const isUnlimited = (limit) => limit && Number(limit.available) === -1;
const fmtAvail = (limit) => (isUnlimited(limit) ? "nielimitowane" : String(limit?.available ?? ""));
const fmtAvailWithUnit = (limit) =>
  isUnlimited(limit) ? "nielimitowane" : `${limit?.available ?? ""} ${limit?.unit ?? ""}`.trim();

function BoolListItems({ obj }) {
  return Object.entries(obj || {})
    .filter(([, v]) => typeof v === "boolean")
    .map(([k, v]) => (
      <li key={k}>
        {prettify(k)}: {v ? "zawiera" : "brak"}
      </li>
    ));
}

function PhoneDetails({ offer }) {
  const byType = useMemo(() => {
    const map = {};
    (offer.services || []).forEach((s) => {
      map[s.service_type] = s;
    });
    return map;
  }, [offer]);

  const roamBits = [
    byType.roaming_voice
      ? isUnlimited(byType.roaming_voice.limit)
        ? "nielimitowane"
        : `${byType.roaming_voice.limit.available} min`
      : null,
    byType.roaming_sms
      ? isUnlimited(byType.roaming_sms.limit)
        ? "nielimitowane"
        : `${byType.roaming_sms.limit.available} SMS`
      : null,
    byType.roaming_data
      ? isUnlimited(byType.roaming_data.limit)
        ? "nielimitowane"
        : `${byType.roaming_data.limit.available} GB`
      : null,
  ].filter(Boolean);

  return (
    <ul className="offer-list">
      {byType.voice && <li>Minuty: {fmtAvail(byType.voice.limit)}</li>}
      {byType.sms && <li>SMS: {fmtAvail(byType.sms.limit)}</li>}
      {byType.mms && <li>MMS: {fmtAvail(byType.mms.limit)}</li>}
      {byType.data && <li>Dane: {fmtAvailWithUnit(byType.data.limit)}</li>}
      {roamBits.length > 0 && <li>Roaming UE: {roamBits.join(", ")}</li>}
      <BoolListItems obj={offer} />
    </ul>
  );
}

function HomeDetails({ offer }) {
  return (
    <ul className="offer-list">
      {offer.speed != null && <li>Prędkość: {offer.speed} Mb/s</li>}
      {offer.limit && <li>Limit: {offer.limit === "unlimited" ? "nielimitowany" : offer.limit}</li>}
      <BoolListItems obj={offer} />
    </ul>
  );
}

function TvDetails({ offer }) {
  return (
    <ul className="offer-list">
      {offer.channels != null && <li>Kanały: {offer.channels}</li>}
      <BoolListItems obj={offer} />
    </ul>
  );
}

function DeviceDetails({ offer }) {
  return (
    <ul className="offer-list">
      <li>Model: {offer.name}</li>
      <BoolListItems obj={offer} />
    </ul>
  );
}

export default function Offers() {
  const { uuid } = useParams();
  const [data, setData] = useState(null);
  const [err, setErr] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const controller = new AbortController();
    let isActive = true;

    (async () => {
      try {
        if (!uuid) return;
        setLoading(true);
        setErr(null);

        const res = await fetch(`${API_URL}/offer/${uuid}`, {
          method: "GET",
          signal: controller.signal,
        });
        if (!res.ok) {
          const t = await res.text().catch(() => "");
          throw new Error(`HTTP ${res.status} ${res.statusText}${t ? ` – ${t}` : ""}`);
        }

        const json = await res.json();
        if (!isActive) return;
        setData(json);
      } catch (e) {
        if (e?.name === "AbortError") return;
        if (!isActive) return;
        setErr(e?.message || "Błąd pobierania oferty.");
      } finally {
        if (isActive) setLoading(false);
      }
    })();

    return () => {
      isActive = false;
      controller.abort();
    };
  }, [uuid, API_URL]);

  const offers = data?.offers || [];

  const total = useMemo(
    () => offers.reduce((sum, o) => sum + (Number(o.price) || 0), 0),
    [offers]
  );

  const bundleTitle = useMemo(
    () => offers.map((o) => TYPE_LABEL[o.type] || o.type).join(" + "),
    [offers]
  );

  const bundleSubtitle = useMemo(
    () => offers.map((o) => o.name).join(" + "),
    [offers]
  );

  if (loading) {
    return (
      <div className="offer-page">
        <h1 className="offer-heading">Wczytywanie oferty…</h1>
      </div>
    );
  }

  if (err) {
    return (
      <div className="offer-page">
        <h1 className="offer-heading">Błąd</h1>
        <p>{err}</p>
      </div>
    );
  }

  return (
    <div className="offer-page">
      <h1 className="offer-heading">Idealna oferta dla Ciebie</h1>

      <section className="offer-card" aria-label="Karta oferty">
        <header className="offer-title">{bundleTitle || "Oferta"}</header>
        <div className="offer-subtitle">{bundleSubtitle}</div>

        <div className="offer-price" aria-label="Cena miesięczna">
          <span className="offer-price-value">{formatPricePln(total)}</span>
          <span className="offer-price-currency">zł</span>
          <span className="offer-price-period">/mies</span>
        </div>

        <button className="offer-buy-btn" type="button">
          KUP
        </button>

        <div className="offer-contents">
          <p className="offer-contents-lead">Oferta zawiera:</p>

          {offers.map((offer, idx) => (
            <div key={idx} className="offer-section">
              <div className="offer-section-title">
                {(TYPE_LABEL[offer.type] || offer.type)}:{" "}
                <span className="offer-section-name">{offer.name}</span>
              </div>

              {offer.type === "phone" && <PhoneDetails offer={offer} />}
              {offer.type === "home" && <HomeDetails offer={offer} />}
              {offer.type === "tv" && <TvDetails offer={offer} />}
              {offer.type === "device" && <DeviceDetails offer={offer} />}
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
