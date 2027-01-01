import * as React from "react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  DEMO_ROLE_KEY,
  recordRegistryIntake,
} from "@/lib/api";
import type {
  HelpFormAddress,
  HelpFormContacts,
  HelpFormName,
  RegistryHelpForm,
  RegistryIntakeResult,
} from "@/lib/api";

const REMEDIES = [
  { value: "RETURN_FILE", label: "Have my documents/file returned" },
  { value: "IMPROVE_COMMUNICATION", label: "Improve communication with the advocate" },
  { value: "IMPROVE_SERVICE", label: "Improve the service provided" },
  { value: "APOLOGY", label: "Receive an apology" },
  { value: "RESOLVE_FEES", label: "Resolve my dispute about fees" },
  { value: "RESOLVE_DISPUTE", label: "Resolve my dispute with the advocate" },
  { value: "OTHER", label: "Other" },
];

const REMEDY_LABELS = Object.fromEntries(
  REMEDIES.map(({ value, label }) => [value, label]),
);

const SUPPORTING_DOCUMENTS = [
  { value: "identity_copy", label: "ID/passport/licence copy" },
  { value: "written_authorization_copy", label: "Written authorization copy" },
  { value: "proof_of_payment_receipt_copy", label: "Payment receipt copy" },
  { value: "mpesa_or_bank_statement_copy", label: "M-Pesa/bank statement copy" },
  { value: "cheque_copy", label: "Cheque copy" },
  { value: "correspondence_copy", label: "Correspondence copy" },
  { value: "fee_agreement_or_contract_copy", label: "Fee agreement/contract copy" },
  { value: "court_document_copy", label: "Court document copy" },
];

function textValue(form: FormData, name: string): string | null {
  const value = String(form.get(name) ?? "").trim();
  return value || null;
}

function booleanValue(form: FormData, name: string): boolean | null {
  const value = form.get(name);
  if (value === "YES") return true;
  if (value === "NO") return false;
  return null;
}

function listValue(form: FormData, name: string): string[] {
  return form.getAll(name).map(String);
}

function commaSeparatedValue(form: FormData, name: string): string[] {
  return (textValue(form, name) ?? "")
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);
}

function nameValue(form: FormData, prefix: string): HelpFormName {
  return {
    surname: textValue(form, `${prefix}.surname`),
    first_name: textValue(form, `${prefix}.first_name`),
    other_names: textValue(form, `${prefix}.other_names`),
    title: textValue(form, `${prefix}.title`),
    identification_type: textValue(form, `${prefix}.identification_type`),
    identification_number: textValue(form, `${prefix}.identification_number`),
  };
}

function addressValue(form: FormData, prefix: string): HelpFormAddress {
  return {
    postal_address: textValue(form, `${prefix}.postal_address`),
    postcode: textValue(form, `${prefix}.postcode`),
    town: textValue(form, `${prefix}.town`),
    building: textValue(form, `${prefix}.building`),
    street: textValue(form, `${prefix}.street`),
    county: textValue(form, `${prefix}.county`),
    sub_county: textValue(form, `${prefix}.sub_county`),
    division: textValue(form, `${prefix}.division`),
    location: textValue(form, `${prefix}.location`),
    sub_location: textValue(form, `${prefix}.sub_location`),
  };
}

function contactsValue(form: FormData, prefix: string): HelpFormContacts {
  return {
    mobile: textValue(form, `${prefix}.mobile`),
    office: textValue(form, `${prefix}.office`),
    home: textValue(form, `${prefix}.home`),
    email: textValue(form, `${prefix}.email`),
  };
}

function fullName(name: HelpFormName): string {
  return [name.first_name, name.other_names, name.surname]
    .filter((part): part is string => Boolean(part))
    .join(" ");
}

function helpFormValue(form: FormData): RegistryHelpForm {
  return {
    schema_version: 1,
    filer: {
      name: nameValue(form, "help_form.filer.name"),
      postal_address: textValue(form, "help_form.filer.postal_address"),
      physical_address: addressValue(form, "help_form.filer.physical_address"),
      contacts: contactsValue(form, "help_form.filer.contacts"),
    },
    represented_person: {
      full_name: textValue(form, "help_form.represented_person.full_name"),
      postal_address: textValue(form, "help_form.represented_person.postal_address"),
      reason: textValue(form, "help_form.represented_person.reason"),
      authorized_to_act: booleanValue(form, "help_form.represented_person.authorized_to_act"),
    },
    respondent_advocate: {
      name: nameValue(form, "help_form.respondent_advocate.name"),
      firm_name: textValue(form, "help_form.respondent_advocate.firm_name"),
      firm_size: textValue(form, "help_form.respondent_advocate.firm_size"),
      postal_address: textValue(form, "help_form.respondent_advocate.postal_address"),
      postcode: textValue(form, "help_form.respondent_advocate.postcode"),
      town: textValue(form, "help_form.respondent_advocate.town"),
      physical_address: addressValue(form, "help_form.respondent_advocate.physical_address"),
      contacts: contactsValue(form, "help_form.respondent_advocate.contacts"),
    },
    relationship_to_advocate: textValue(form, "help_form.relationship_to_advocate"),
    other_relationship: textValue(form, "help_form.other_relationship"),
    client_matter: {
      first_contact_date: textValue(form, "help_form.client_matter.first_contact_date"),
      last_contact_date: textValue(form, "help_form.client_matter.last_contact_date"),
      complaint_raised_in_writing: booleanValue(form, "help_form.client_matter.complaint_raised_in_writing"),
      raised_with: textValue(form, "help_form.client_matter.raised_with"),
      correspondence_enclosed: booleanValue(form, "help_form.client_matter.correspondence_enclosed"),
      why_not_raised_in_writing: textValue(form, "help_form.client_matter.why_not_raised_in_writing"),
      advocate_file_reference: textValue(form, "help_form.client_matter.advocate_file_reference"),
      first_raised_date: textValue(form, "help_form.client_matter.first_raised_date"),
      advocate_stopped_acting: booleanValue(form, "help_form.client_matter.advocate_stopped_acting"),
      last_contact_details: textValue(form, "help_form.client_matter.last_contact_details"),
      fee_note_received: booleanValue(form, "help_form.client_matter.fee_note_received"),
      written_fee_agreement: booleanValue(form, "help_form.client_matter.written_fee_agreement"),
      no_written_fee_agreement_understanding: textValue(form, "help_form.client_matter.no_written_fee_agreement_understanding"),
      fees_paid: booleanValue(form, "help_form.client_matter.fees_paid"),
      amount_paid: textValue(form, "help_form.client_matter.amount_paid"),
      receipts_issued: booleanValue(form, "help_form.client_matter.receipts_issued"),
      taken_to_court_for_fees: textValue(form, "help_form.client_matter.taken_to_court_for_fees"),
      fee_proceedings_date: textValue(form, "help_form.client_matter.fee_proceedings_date"),
    },
    new_advocate: {
      instructed: booleanValue(form, "help_form.new_advocate.instructed"),
      name: nameValue(form, "help_form.new_advocate.name"),
      firm_name: textValue(form, "help_form.new_advocate.firm_name"),
      postal_address: textValue(form, "help_form.new_advocate.postal_address"),
      postcode: textValue(form, "help_form.new_advocate.postcode"),
      physical_address: addressValue(form, "help_form.new_advocate.physical_address"),
      contacts: contactsValue(form, "help_form.new_advocate.contacts"),
      date_instructed: textValue(form, "help_form.new_advocate.date_instructed"),
      may_contact: booleanValue(form, "help_form.new_advocate.may_contact"),
    },
    work_details: {
      work_description: textValue(form, "help_form.work_details.work_description"),
      status: textValue(form, "help_form.work_details.status"),
      suit_filed: booleanValue(form, "help_form.work_details.suit_filed"),
      suit_number: textValue(form, "help_form.work_details.suit_number"),
      court: textValue(form, "help_form.work_details.court"),
      parties: textValue(form, "help_form.work_details.parties"),
      stage: textValue(form, "help_form.work_details.stage"),
      court_documents: commaSeparatedValue(form, "help_form.work_details.court_documents"),
    },
    estate_details: {
      estate_matter: booleanValue(form, "help_form.estate_details.estate_matter"),
      deceased_name: textValue(form, "help_form.estate_details.deceased_name"),
      date_of_death: textValue(form, "help_form.estate_details.date_of_death"),
      administrators: textValue(form, "help_form.estate_details.administrators"),
      is_beneficiary: booleanValue(form, "help_form.estate_details.is_beneficiary"),
      other_beneficiaries: textValue(form, "help_form.estate_details.other_beneficiaries"),
    },
    road_accident_details: {
      road_accident_matter: booleanValue(form, "help_form.road_accident_details.road_accident_matter"),
      persons_injured_or_killed: textValue(form, "help_form.road_accident_details.persons_injured_or_killed"),
      insured_or_defendant: textValue(form, "help_form.road_accident_details.insured_or_defendant"),
      insurer: textValue(form, "help_form.road_accident_details.insurer"),
      policy_number: textValue(form, "help_form.road_accident_details.policy_number"),
      claim_number: textValue(form, "help_form.road_accident_details.claim_number"),
      settlement_amount: textValue(form, "help_form.road_accident_details.settlement_amount"),
      amount_paid_to_beneficiary: textValue(form, "help_form.road_accident_details.amount_paid_to_beneficiary"),
    },
    complaint_description: textValue(form, "help_form.complaint_description"),
    requested_remedies: listValue(form, "help_form.requested_remedies"),
    documents_requested_back: commaSeparatedValue(form, "help_form.documents_requested_back"),
    other_remedy_details: textValue(form, "help_form.other_remedy_details"),
    declaration_date: textValue(form, "help_form.declaration_date"),
  };
}

function TextField({
  name,
  label,
  type = "text",
  required = false,
}: {
  name: string;
  label: string;
  type?: string;
  required?: boolean;
}) {
  return (
    <label className="space-y-1 text-sm">
      <span>{label}</span>
      <Input name={name} type={type} required={required} />
    </label>
  );
}

function TextAreaField({
  name,
  label,
  required = false,
  minLength,
}: {
  name: string;
  label: string;
  required?: boolean;
  minLength?: number;
}) {
  return (
    <label className="space-y-1 text-sm">
      <span>{label}</span>
      <textarea className="input min-h-20" name={name} required={required} minLength={minLength} />
    </label>
  );
}

function YesNoField({ name, label }: { name: string; label: string }) {
  return (
    <label className="space-y-1 text-sm">
      <span>{label}</span>
      <select className="input" name={name} defaultValue="">
        <option value="">Not recorded</option>
        <option value="YES">Yes</option>
        <option value="NO">No</option>
      </select>
    </label>
  );
}

export function StaffDashboard() {
  const isRegistry = window.sessionStorage.getItem(DEMO_ROLE_KEY) === "REGISTRY";
  const [submitting, setSubmitting] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);
  const [result, setResult] = React.useState<RegistryIntakeResult | null>(null);
  const [filedOnBehalf, setFiledOnBehalf] = React.useState(false);

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    const filedOnBehalf = form.get("filed_on_behalf") === "on";
    const helpForm = helpFormValue(form);
    const complainantName = filedOnBehalf
      ? helpForm.represented_person.full_name
      : fullName(helpForm.filer.name);
    const advocateName = fullName(helpForm.respondent_advocate.name);
    const remedies = helpForm.requested_remedies;
    if (!complainantName) {
      setError(filedOnBehalf
        ? "Enter the represented complainant's full name."
        : "Enter the filer's full name.");
      return;
    }
    if (!advocateName) {
      setError("Enter the name of the advocate complained about.");
      return;
    }
    if (!helpForm.complaint_description || helpForm.complaint_description.length < 20) {
      setError("Describe the complaint in at least 20 characters.");
      return;
    }
    if (remedies.length === 0) {
      setError("Select at least one requested outcome from the Help Form.");
      return;
    }
    if (remedies.includes("OTHER") && !helpForm.other_remedy_details) {
      setError("Describe the other requested outcome.");
      return;
    }
    setSubmitting(true);
    setError(null);
    setResult(null);
    try {
      const remedyLabels = remedies.map((remedy) =>
        remedy === "OTHER"
          ? helpForm.other_remedy_details ?? ""
          : REMEDY_LABELS[remedy] ?? remedy,
      );
      const filerContacts = helpForm.filer.contacts;
      const receipt = await recordRegistryIntake({
        complaint: {
          complainant_name: complainantName,
          complainant_email: filedOnBehalf ? null : filerContacts.email ?? null,
          complainant_phone: filedOnBehalf
            ? null
            : filerContacts.mobile ?? filerContacts.office ?? filerContacts.home ?? null,
          respondent_advocate: advocateName,
          respondent_firm: helpForm.respondent_advocate.firm_name ?? "",
          grounds: [],
          summary: helpForm.complaint_description,
          remedy_requested: remedyLabels.join("; "),
          requested_amount: null,
        },
        help_form: helpForm,
        receipt: {
          channel: String(form.get("channel")) as "PHYSICAL" | "EMAIL",
          received_at: new Date(String(form.get("received_at"))).toISOString(),
          form_language: String(form.get("form_language")) as "ENGLISH" | "KISWAHILI",
          form_signed: form.get("form_signed") === "on",
          filed_on_behalf: filedOnBehalf,
          authorization_received: filedOnBehalf
            ? form.get("authorization_received") === "on"
            : null,
          documents_received: [
            ...listValue(form, "documents_received"),
            ...commaSeparatedValue(form, "documents_received_other"),
          ],
          file_reference_number: String(form.get("file_reference_number")),
          tracking_number: String(form.get("tracking_number")),
          physical_docket_location: String(form.get("physical_docket_location") || "") || null,
        },
      });
      setResult(receipt);
      formElement.reset();
      setFiledOnBehalf(false);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to record Registry intake");
    } finally {
      setSubmitting(false);
    }
  }

  if (!isRegistry) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-bold text-navy-900">Registry intake</h1>
        <p role="alert" className="text-amber-800">
          Select the Registry demo identity to record a receipt. Demo roles are
          simulated and do not verify staff identity.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-navy-900">Registry intake</h1>
      <p className="text-slate-600">
        Record receipt metadata and the ACC Help Form answers. This does not make
        a jurisdiction or merits decision.
      </p>
      <p className="rounded border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">
        Demo only; do not enter real personal data. The paper Help Form says
        information may be disclosed to the advocate and asks for copies, not
        originals. Record copies of identity, authorization, payment proof,
        correspondence, agreements, and court documents; do not accept
        irreplaceable originals. Documents are not uploaded here. Confirm the
        digital privacy notice, access rules, and retention schedule with ACC
        before live use.
      </p>

      {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
      {result && (
        <Card role="status" aria-label="Registry receipt result">
          <h2 className="font-bold text-navy-900">Receipt recorded</h2>
          <dl className="mt-2 grid gap-1 text-sm">
            <div><dt className="inline font-medium">Internal case ID: </dt><dd className="inline">{result.id}</dd></div>
            <div><dt className="inline font-medium">File Reference Number: </dt><dd className="inline">{result.file_reference_number}</dd></div>
            <div><dt className="inline font-medium">Tracking Number: </dt><dd className="inline">{result.tracking_number}</dd></div>
            <div><dt className="inline font-medium">Receipt check: </dt><dd className="inline">{result.receipt_status}</dd></div>
          </dl>
          {result.completion_gaps.length > 0 && (
            <p className="mt-2 text-sm text-amber-800">
              Follow-up needed: {result.completion_gaps.join(", ")}
            </p>
          )}
        </Card>
      )}

      <Card>
        <form onSubmit={handleSubmit} className="space-y-6">
          <fieldset className="grid gap-4 md:grid-cols-2">
            <legend className="mb-3 font-bold text-navy-900">Receipt and Registry docket</legend>
            <label className="space-y-1 text-sm">
              <span>Received through</span>
              <select className="input" name="channel" required defaultValue="PHYSICAL">
                <option value="PHYSICAL">Physical / walk-in / post</option>
                <option value="EMAIL">Email</option>
              </select>
            </label>
            <label className="space-y-1 text-sm">
              <span>Date and time received</span>
              <Input name="received_at" type="datetime-local" required />
            </label>
            <label className="space-y-1 text-sm">
              <span>Help Form language</span>
              <select className="input" name="form_language" required defaultValue="ENGLISH">
                <option value="ENGLISH">English</option>
                <option value="KISWAHILI">Kiswahili</option>
              </select>
            </label>
            <label className="space-y-1 text-sm">
              <span>File Reference Number (manual)</span>
              <Input name="file_reference_number" required />
            </label>
            <label className="space-y-1 text-sm">
              <span>Tracking Number (manual)</span>
              <Input name="tracking_number" required />
            </label>
            <label className="space-y-1 text-sm">
              <span>Physical docket location</span>
              <Input name="physical_docket_location" />
            </label>
            <label className="flex items-center gap-2 text-sm">
              <input name="form_signed" type="checkbox" />
              Signed Help Form received
            </label>
            <label className="flex items-center gap-2 text-sm">
              <input
                name="filed_on_behalf"
                type="checkbox"
                checked={filedOnBehalf}
                onChange={(event) => setFiledOnBehalf(event.target.checked)}
              />
              Filed on behalf of another person
            </label>
            {filedOnBehalf && (
              <label className="flex items-center gap-2 text-sm">
                <input name="authorization_received" type="checkbox" />
                Written authorization received
              </label>
            )}
            <div className="space-y-2 text-sm md:col-span-2">
              <p>Supporting copies received (select all that apply)</p>
              <div className="grid gap-2 sm:grid-cols-2">
                {SUPPORTING_DOCUMENTS.map((document) => (
                  <label key={document.value} className="flex items-center gap-2">
                    <input
                      type="checkbox"
                      name="documents_received"
                      value={document.value}
                    />
                    {document.label}
                  </label>
                ))}
              </div>
              <label className="block space-y-1">
                <span>Other supporting copy/copies</span>
                <Input name="documents_received_other" placeholder="Describe other copies received" />
              </label>
            </div>
          </fieldset>

          <fieldset className="grid gap-4 md:grid-cols-2">
            <legend className="mb-3 font-bold text-navy-900">Section One: Personal details</legend>
            <TextField name="help_form.filer.name.surname" label="Your surname" required />
            <TextField name="help_form.filer.name.first_name" label="Your first name" required />
            <TextField name="help_form.filer.name.other_names" label="Your other name(s)" />
            <TextField name="help_form.filer.name.title" label="Title (Mr, Mrs, Miss, other)" />
            <TextField name="help_form.filer.name.identification_type" label="ID type" />
            <TextField name="help_form.filer.name.identification_number" label="ID/passport/licence number" />
            <TextField name="help_form.filer.postal_address" label="Your postal address" />
            <TextField name="help_form.filer.physical_address.town" label="Your town" />
            <TextField name="help_form.filer.physical_address.county" label="Your county" />
            <TextField name="help_form.filer.physical_address.sub_county" label="Your sub-county" />
            <TextField name="help_form.filer.physical_address.division" label="Your division" />
            <TextField name="help_form.filer.physical_address.location" label="Your location" />
            <TextField name="help_form.filer.physical_address.sub_location" label="Your sub-location" />
            <TextField name="help_form.filer.contacts.mobile" label="Your mobile telephone" />
            <TextField name="help_form.filer.contacts.office" label="Your office telephone" />
            <TextField name="help_form.filer.contacts.home" label="Your home telephone" />
            <TextField name="help_form.filer.contacts.email" label="Your email" type="email" />
            <label className="flex items-center gap-2 text-sm md:col-span-2">
              <input
                name="filed_on_behalf"
                type="checkbox"
                checked={filedOnBehalf}
                onChange={(event) => setFiledOnBehalf(event.target.checked)}
              />
              I am making this complaint on behalf of another person
            </label>
            {filedOnBehalf && (
              <>
                <TextField name="help_form.represented_person.full_name" label="Represented complainant's full name" required />
                <TextField name="help_form.represented_person.postal_address" label="Represented complainant's postal address" />
                <TextAreaField name="help_form.represented_person.reason" label="Reason for acting on their behalf" />
                <YesNoField name="help_form.represented_person.authorized_to_act" label="Are you authorized to act for this person?" />
              </>
            )}
          </fieldset>

          <fieldset className="grid gap-4 md:grid-cols-2">
            <legend className="mb-3 font-bold text-navy-900">Section Two: Advocate complained about</legend>
            <TextField name="help_form.respondent_advocate.name.surname" label="Advocate's surname" required />
            <TextField name="help_form.respondent_advocate.name.first_name" label="Advocate's first name" required />
            <TextField name="help_form.respondent_advocate.name.other_names" label="Advocate's other name(s)" />
            <TextField name="help_form.respondent_advocate.firm_name" label="Advocate's law firm" />
            <label className="space-y-1 text-sm">
              <span>Number of advocates in firm</span>
              <select className="input" name="help_form.respondent_advocate.firm_size" defaultValue="">
                <option value="">Not recorded</option>
                <option value="SOLE_PRACTITIONER">Sole practitioner</option>
                <option value="2-10">2-10</option>
                <option value="ABOVE_11">Above 11</option>
                <option value="UNKNOWN">Unknown</option>
              </select>
            </label>
            <TextField name="help_form.respondent_advocate.postal_address" label="Advocate's postal address" />
            <TextField name="help_form.respondent_advocate.postcode" label="Advocate's postcode" />
            <TextField name="help_form.respondent_advocate.town" label="Advocate's town" />
            <TextField name="help_form.respondent_advocate.physical_address.building" label="Advocate's building" />
            <TextField name="help_form.respondent_advocate.physical_address.street" label="Advocate's street" />
            <TextField name="help_form.respondent_advocate.physical_address.town" label="Advocate's physical-address town" />
            <TextField name="help_form.respondent_advocate.contacts.office" label="Advocate's office telephone" />
            <TextField name="help_form.respondent_advocate.contacts.mobile" label="Advocate's mobile telephone" />
            <TextField name="help_form.respondent_advocate.contacts.email" label="Advocate's email" type="email" />
            <label className="space-y-1 text-sm">
              <span>Your relationship to the advocate</span>
              <select className="input" name="help_form.relationship_to_advocate" defaultValue="">
                <option value="">Select if provided</option>
                <option value="CLIENT">Client</option>
                <option value="FORMER_CLIENT">Former client</option>
                <option value="OPPOSING_ADVOCATE">Opposing advocate</option>
                <option value="OPPOSING_PARTY">Opposing party</option>
                <option value="OTHER">Other</option>
              </select>
            </label>
            <TextField name="help_form.other_relationship" label="Other relationship" />
          </fieldset>

          <details className="rounded border border-slate-200 p-4">
            <summary className="cursor-pointer font-bold text-navy-900">
              Section Two: Client and fee details (if applicable)
            </summary>
            <div className="mt-4 grid gap-4 md:grid-cols-2">
              <TextField name="help_form.client_matter.first_contact_date" label="Date of first contact" type="date" />
              <TextField name="help_form.client_matter.last_contact_date" label="Date of last contact" type="date" />
              <YesNoField name="help_form.client_matter.complaint_raised_in_writing" label="Raised complaint in writing with advocate/partner?" />
              <TextField name="help_form.client_matter.raised_with" label="If yes, with whom?" />
              <YesNoField name="help_form.client_matter.correspondence_enclosed" label="Relevant correspondence enclosed?" />
              <TextAreaField name="help_form.client_matter.why_not_raised_in_writing" label="If not raised in writing, why?" />
              <TextField name="help_form.client_matter.advocate_file_reference" label="Advocate's file reference" />
              <TextField name="help_form.client_matter.first_raised_date" label="When was the complaint first raised?" type="date" />
              <YesNoField name="help_form.client_matter.advocate_stopped_acting" label="Has the advocate said they will no longer act?" />
              <TextAreaField name="help_form.client_matter.last_contact_details" label="Last contact and what occurred" />
              <YesNoField name="help_form.client_matter.fee_note_received" label="Received a fee note/invoice/bill?" />
              <YesNoField name="help_form.client_matter.written_fee_agreement" label="Written fee agreement?" />
              <TextAreaField name="help_form.client_matter.no_written_fee_agreement_understanding" label="If no written agreement, understanding of fees" />
              <YesNoField name="help_form.client_matter.fees_paid" label="Paid fees to the advocate?" />
              <TextField name="help_form.client_matter.amount_paid" label="Amount paid (KSh)" />
              <YesNoField name="help_form.client_matter.receipts_issued" label="Receipts issued?" />
              <label className="space-y-1 text-sm">
                <span>Taken to court for unpaid fees?</span>
                <select className="input" name="help_form.client_matter.taken_to_court_for_fees" defaultValue="">
                  <option value="">Not recorded</option>
                  <option value="YES">Yes</option>
                  <option value="NO">No</option>
                  <option value="UNKNOWN">I do not know</option>
                </select>
              </label>
              <TextField name="help_form.client_matter.fee_proceedings_date" label="Date those proceedings began" type="date" />
            </div>
          </details>

          <details className="rounded border border-slate-200 p-4">
            <summary className="cursor-pointer font-bold text-navy-900">
              Section Two: New advocate (if applicable)
            </summary>
            <div className="mt-4 grid gap-4 md:grid-cols-2">
              <YesNoField name="help_form.new_advocate.instructed" label="Instructed a new advocate in the same matter?" />
              <TextField name="help_form.new_advocate.name.surname" label="New advocate's surname" />
              <TextField name="help_form.new_advocate.name.first_name" label="New advocate's first name" />
              <TextField name="help_form.new_advocate.name.other_names" label="New advocate's other names" />
              <TextField name="help_form.new_advocate.firm_name" label="New advocate's firm" />
              <TextField name="help_form.new_advocate.postal_address" label="New advocate's postal address" />
              <TextField name="help_form.new_advocate.postcode" label="New advocate's postcode" />
              <TextField name="help_form.new_advocate.physical_address.building" label="New advocate's building" />
              <TextField name="help_form.new_advocate.physical_address.street" label="New advocate's street" />
              <TextField name="help_form.new_advocate.physical_address.town" label="New advocate's town" />
              <TextField name="help_form.new_advocate.contacts.office" label="New advocate's office telephone" />
              <TextField name="help_form.new_advocate.contacts.mobile" label="New advocate's mobile telephone" />
              <TextField name="help_form.new_advocate.contacts.email" label="New advocate's email" type="email" />
              <TextField name="help_form.new_advocate.date_instructed" label="Date instructed" type="date" />
              <YesNoField name="help_form.new_advocate.may_contact" label="May ACC contact the new advocate?" />
            </div>
          </details>

          <fieldset className="grid gap-4 md:grid-cols-2">
            <legend className="mb-3 font-bold text-navy-900">Section Three: Kind of legal work</legend>
            <TextAreaField name="help_form.work_details.work_description" label="What legal work did you instruct the advocate to do?" />
            <TextAreaField name="help_form.work_details.status" label="Status of the legal work" />
            <YesNoField name="help_form.work_details.suit_filed" label="Has a suit been filed?" />
            <TextField name="help_form.work_details.suit_number" label="Suit number" />
            <TextField name="help_form.work_details.court" label="Court" />
            <TextField name="help_form.work_details.parties" label="Parties involved" />
            <TextField name="help_form.work_details.stage" label="Stage reached" />
            <TextField name="help_form.work_details.court_documents" label="Court documents received (comma-separated)" />
          </fieldset>

          <details className="rounded border border-slate-200 p-4">
            <summary className="cursor-pointer font-bold text-navy-900">
              Section Four: Estate details (if applicable)
            </summary>
            <div className="mt-4 grid gap-4 md:grid-cols-2">
              <YesNoField name="help_form.estate_details.estate_matter" label="Does the matter concern a deceased person's estate?" />
              <TextField name="help_form.estate_details.deceased_name" label="Name of deceased" />
              <TextField name="help_form.estate_details.date_of_death" label="Date of death" type="date" />
              <TextAreaField name="help_form.estate_details.administrators" label="Executors/administrators and addresses" />
              <YesNoField name="help_form.estate_details.is_beneficiary" label="Are you a beneficiary?" />
              <TextAreaField name="help_form.estate_details.other_beneficiaries" label="Other beneficiaries and addresses" />
            </div>
          </details>

          <details className="rounded border border-slate-200 p-4">
            <summary className="cursor-pointer font-bold text-navy-900">
              Section Four: Road accident details (if applicable)
            </summary>
            <div className="mt-4 grid gap-4 md:grid-cols-2">
              <YesNoField name="help_form.road_accident_details.road_accident_matter" label="Does the matter relate to a road accident?" />
              <TextAreaField name="help_form.road_accident_details.persons_injured_or_killed" label="Persons injured or killed and addresses" />
              <TextAreaField name="help_form.road_accident_details.insured_or_defendant" label="Insured/defendant and address" />
              <TextAreaField name="help_form.road_accident_details.insurer" label="Insurer and address" />
              <TextField name="help_form.road_accident_details.policy_number" label="Insurance policy number" />
              <TextField name="help_form.road_accident_details.claim_number" label="Insurance claim number" />
              <TextField name="help_form.road_accident_details.settlement_amount" label="Compensation awarded/settlement (KSh)" />
              <TextField name="help_form.road_accident_details.amount_paid_to_beneficiary" label="Amount paid to you/beneficiary (KSh)" />
            </div>
          </details>

          <fieldset className="grid gap-4">
            <legend className="mb-3 font-bold text-navy-900">Section Five: What is your complaint?</legend>
            <TextAreaField
              name="help_form.complaint_description"
              label="What are you dissatisfied with or what do you think the advocate did wrong or failed to do?"
              required
              minLength={20}
            />
          </fieldset>

          <fieldset className="grid gap-4 md:grid-cols-2">
            <legend className="mb-3 font-bold text-navy-900">Section Six: What would put things right?</legend>
            {REMEDIES.map((remedy) => (
              <label key={remedy.value} className="flex items-center gap-2 text-sm">
                <input type="checkbox" name="help_form.requested_remedies" value={remedy.value} />
                {remedy.label}
              </label>
            ))}
            <TextField name="help_form.documents_requested_back" label="If requesting file/documents, specify (comma-separated)" />
            <TextAreaField name="help_form.other_remedy_details" label="Details of other requested outcome" />
            <TextField name="help_form.declaration_date" label="Declaration date" type="date" />
          </fieldset>

          <Button type="submit" disabled={submitting}>
            {submitting ? "Recording receipt…" : "Record Registry receipt"}
          </Button>
        </form>
      </Card>
    </div>
  );
}
