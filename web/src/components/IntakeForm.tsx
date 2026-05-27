"use client";

import { useState } from "react";
import type { Challenge, SearchCriteria } from "@/lib/api";

export type IntakeValues = SearchCriteria;

type Props = {
  challenges: Challenge[];
  submitting: boolean;
  onSubmit: (values: IntakeValues) => void;
};

const emptyValues: IntakeValues = {
  title: "",
  product_need: "",
  specifications: "",
  target_species: "",
  target_markets: "",
  constraints: "",
};

function fromChallenge(c: Challenge): IntakeValues {
  const markets = c.distribution
    ? Object.entries(c.distribution)
        .map(([k, v]) => `${k}:${v}`)
        .join(", ")
    : "";
  return {
    title: c.title,
    product_need: c.product_need,
    specifications: (c.specifications ?? []).join("\n"),
    target_species: "",
    target_markets: markets,
    constraints: "FAMIQS or equivalent certification\nEvidence from public certification register",
  };
}

export function IntakeForm({ challenges, submitting, onSubmit }: Props) {
  const [values, setValues] = useState<IntakeValues>(emptyValues);
  const [selectedTemplate, setSelectedTemplate] = useState("");

  const applyTemplate = (id: string) => {
    setSelectedTemplate(id);
    const c = challenges.find((x) => x.id === id);
    if (c) setValues(fromChallenge(c));
    else setValues(emptyValues);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!values.title.trim() || !values.product_need.trim()) return;
    onSubmit(values);
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      <div className="rounded-xl border border-evonik-purple/40 bg-slate-900/80 p-6">
        <h2 className="text-xl font-semibold">What are you looking for?</h2>
        <p className="mt-1 text-sm text-slate-400">
          Describe your partnership goal and criteria. We will search the Phase 1
          market index and run the full agent workflow.
        </p>

        {challenges.length > 0 && (
          <div className="mt-4">
            <label className="text-xs uppercase tracking-wide text-slate-500">
              Optional: start from a demo template
            </label>
            <select
              className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
              value={selectedTemplate}
              onChange={(e) => applyTemplate(e.target.value)}
            >
              <option value="">— Select template —</option>
              {challenges.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.title}
                </option>
              ))}
            </select>
          </div>
        )}

        <div className="mt-4 space-y-4">
          <Field
            label="Partnership goal (short title)"
            required
            value={values.title}
            onChange={(title) => setValues((v) => ({ ...v, title }))}
            placeholder="e.g. New tributyrin supplier for SpeoCare T60"
          />
          <Field
            label="Product / ingredient you need"
            required
            multiline
            value={values.product_need}
            onChange={(product_need) => setValues((v) => ({ ...v, product_need }))}
            placeholder="e.g. Tributyrin feed additive, min. 60% active content, for swine starter diets"
          />
          <Field
            label="Technical specifications (one per line)"
            multiline
            value={values.specifications}
            onChange={(specifications) => setValues((v) => ({ ...v, specifications }))}
            placeholder={"Minimum 60% tributyrin\nNo pesticide residues"}
          />
          <Field
            label="Target species (optional)"
            value={values.target_species}
            onChange={(target_species) => setValues((v) => ({ ...v, target_species }))}
            placeholder="e.g. broilers, piglets, laying hens"
          />
          <Field
            label="Target markets (country:tons per year, comma-separated)"
            value={values.target_markets}
            onChange={(target_markets) => setValues((v) => ({ ...v, target_markets }))}
            placeholder="US:1000, EU:500, India:500"
          />
          <Field
            label="Must-have criteria (one per line)"
            multiline
            value={values.constraints}
            onChange={(constraints) => setValues((v) => ({ ...v, constraints }))}
            placeholder={
              "FAMIQS certified manufacturing site\nWilling to supply EU and US\nOrganic or non-GMO if required"
            }
          />
        </div>

        <button
          type="submit"
          disabled={submitting || !values.title.trim() || !values.product_need.trim()}
          className="mt-6 w-full rounded-lg bg-evonik-teal px-4 py-3 font-semibold text-slate-950 transition hover:bg-teal-400 disabled:opacity-50"
        >
          {submitting ? "Searching partners…" : "Start search"}
        </button>
      </div>
    </form>
  );
}

function Field({
  label,
  value,
  onChange,
  placeholder,
  required,
  multiline,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  placeholder?: string;
  required?: boolean;
  multiline?: boolean;
}) {
  const className =
    "mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-600 focus:border-evonik-teal focus:outline-none";
  return (
    <div>
      <label className="text-xs uppercase tracking-wide text-slate-500">
        {label}
        {required && <span className="text-evonik-purple"> *</span>}
      </label>
      {multiline ? (
        <textarea
          rows={3}
          required={required}
          className={className}
          value={value}
          placeholder={placeholder}
          onChange={(e) => onChange(e.target.value)}
        />
      ) : (
        <input
          type="text"
          required={required}
          className={className}
          value={value}
          placeholder={placeholder}
          onChange={(e) => onChange(e.target.value)}
        />
      )}
    </div>
  );
}
