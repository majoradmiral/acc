import * as React from "react";
import { CheckCircle2 } from "lucide-react";

type Language = "en" | "sw";

interface IntakeValues {
  filerName: string;
  filerId: string;
  email: string;
  phone: string;
  filingForSomeoneElse: boolean;
  representedPersonName: string;
  authorizationAvailable: boolean;
  advocateName: string;
  firmName: string;
  firstContactDate: string;
  lastContactDate: string;
  advocateFileReference: string;
  feeArrangement: string;
  workDescription: string;
  courtName: string;
  courtFileNumber: string;
  complaintDescription: string;
  remedies: string[];
  otherRemedy: string;
  requestedAmount: string;
  documents: string[];
}

interface ValidationError {
  fieldId: string;
  message: string;
}

const INITIAL_VALUES: IntakeValues = {
  filerName: "",
  filerId: "",
  email: "",
  phone: "",
  filingForSomeoneElse: false,
  representedPersonName: "",
  authorizationAvailable: false,
  advocateName: "",
  firmName: "",
  firstContactDate: "",
  lastContactDate: "",
  advocateFileReference: "",
  feeArrangement: "",
  workDescription: "",
  courtName: "",
  courtFileNumber: "",
  complaintDescription: "",
  remedies: [],
  otherRemedy: "",
  requestedAmount: "",
  documents: [],
};

const EN = {
  title: "File a complaint",
  intro: "We will go through a few questions one step at a time. You can review your answers before you finish.",
  skipToForm: "Skip to complaint questions",
  languageLabel: "Choose the language you are most comfortable using",
  english: "English",
  kiswahili: "Kiswahili",
  demoNotice: "Demonstration only. Do not enter real personal information. Your answers stay in this page's memory and are not sent or saved.",
  unofficialTranslation: "Kiswahili wording is a plain-language demo translation and must be reviewed before official use.",
  step: (number: number, name: string) => `Step ${number} of 6: ${name}`,
  progress: "Form progress",
  applicationProgress: "Application progress",
  completed: "Completed",
  current: "Current",
  notStarted: "Not started",
  stepNames: [
    "About you",
    "About the advocate",
    "About the legal matter",
    "What would you like done?",
    "Supporting copies",
    "Review your answers",
  ],
  filerName: "Your full name",
  filerNameHelp: "Enter the name of the person completing this form.",
  filerId: "ID, passport, or driver's licence number (optional in this demo)",
  email: "Email address (optional)",
  phone: "Phone number (optional)",
  filingForSomeoneElse: "I am filing for someone else",
  representedPersonName: "Full name of the person you are representing",
  authorizationAvailable: "I have a written authorization letter",
  advocateName: "Advocate's name",
  advocateNameHelp: "Enter the name of the advocate you are complaining about.",
  firmName: "Law firm name (if known)",
  firstContactDate: "Date you first contacted the advocate (optional)",
  lastContactDate: "Date you last contacted the advocate (optional)",
  advocateFileReference: "Advocate or firm file reference (optional)",
  feeArrangement: "What fee arrangement did you have? (optional)",
  workDescription: "What legal work did the advocate agree to do? (optional)",
  courtName: "Court or tribunal (if relevant)",
  courtFileNumber: "Court or case file number (if known)",
  complaintDescription: "What happened?",
  complaintHelp: "Use your own words. You do not need legal terms. Include dates or amounts only if you know them.",
  remediesLegend: "What would you like the Commission to help with?",
  remedies: [
    { value: "RETURN_FILE", label: "Return my file or documents" },
    { value: "COMMUNICATION", label: "Improve communication" },
    { value: "APOLOGY", label: "Receive an apology" },
    { value: "FEES", label: "Help resolve a fee dispute" },
    { value: "OTHER", label: "Something else" },
  ],
  otherRemedy: "Please describe what else you would like done",
  requestedAmount: "Amount in dispute, if any (optional)",
  documentsLegend: "Which supporting copies do you have?",
  documents: [
    { value: "identity", label: "Copy of an ID, passport, or licence" },
    { value: "payment", label: "Payment receipts or proof of payment" },
    { value: "bank", label: "M-Pesa or bank statement" },
    { value: "cheque", label: "Cheque copy" },
    { value: "correspondence", label: "Letters, messages, or emails" },
    { value: "agreement", label: "Fee agreement or contract" },
    { value: "court", label: "Court documents" },
  ],
  copiesOnly: "Provide copies, not irreplaceable originals. This demo does not upload documents.",
  review: "Review your answers",
  filingAs: "Filing as",
  forAnother: "Filing for another person",
  representedPerson: "Person represented",
  authorization: "Written authorization letter",
  available: "Available",
  notRecorded: "Not recorded",
  applicant: "Applicant",
  advocate: "Advocate",
  legalMatter: "Legal matter",
  requestedRemedy: "Requested outcome",
  evidence: "Supporting copies",
  noSelection: "No selection",
  amount: "Amount",
  back: "Back",
  continue: "Continue",
  reviewButton: "Review answers",
  finish: "Finish demo preview",
  restart: "Start again",
  errorName: "Your name is required.",
  errorRepresentedName: "Enter the name of the person you are representing.",
  errorAdvocate: "The advocate's name is required.",
  errorDescription: "Please describe what happened.",
  errorRemedy: "Choose at least one outcome you would like help with.",
  errorOtherRemedy: "Describe the other outcome you are requesting.",
  fixAnswer: "Go to the answer that needs attention",
  previewComplete: "Preview complete",
  notSubmitted: "Your answers were not sent or saved. This demonstration does not file a complaint.",
  startAgain: "Start another demo preview",
} as const;

const SW = {
  title: "Wasilisha malalamiko",
  intro: "Tutapitia maswali machache hatua kwa hatua. Unaweza kukagua majibu yako kabla ya kumaliza.",
  skipToForm: "Ruka hadi maswali ya malalamiko",
  languageLabel: "Chagua lugha unayoielewa vizuri zaidi",
  english: "Kiingereza",
  kiswahili: "Kiswahili",
  demoNotice: "Onyesho pekee. Usiweke taarifa halisi za kibinafsi. Majibu yako yanabaki kwenye ukurasa huu na hayatatumwa wala kuhifadhiwa.",
  unofficialTranslation: "Maneno haya ya Kiswahili ni tafsiri rahisi ya onyesho; lazima yapitiwe kabla ya matumizi rasmi.",
  step: (number: number, name: string) => `Hatua ya ${number} kati ya 6: ${name}`,
  progress: "Maendeleo ya fomu",
  applicationProgress: "Maendeleo ya maombi",
  completed: "Imekamilika",
  current: "Sasa",
  notStarted: "Haijaanza",
  stepNames: [
    "Kuhusu wewe",
    "Kuhusu wakili",
    "Kuhusu jambo la kisheria",
    "Ungependa nini kifanyike?",
    "Nakala za nyaraka",
    "Kagua majibu yako",
  ],
  filerName: "Majina yako kamili",
  filerNameHelp: "Andika majina ya mtu anayejaza fomu hii.",
  filerId: "Nambari ya kitambulisho, pasipoti au leseni (si lazima katika onyesho hili)",
  email: "Anwani ya barua pepe (si lazima)",
  phone: "Nambari ya simu (si lazima)",
  filingForSomeoneElse: "Ninawasilisha kwa niaba ya mtu mwingine",
  representedPersonName: "Majina kamili ya mtu unayemwakilisha",
  authorizationAvailable: "Nina barua ya idhini iliyoandikwa",
  advocateName: "Majina ya wakili",
  advocateNameHelp: "Andika majina ya wakili unayemlalamikia.",
  firmName: "Jina la kampuni ya mawakili (ikiwa unalijua)",
  firstContactDate: "Tarehe uliyowasiliana na wakili kwa mara ya kwanza (si lazima)",
  lastContactDate: "Tarehe ya mawasiliano yako ya mwisho na wakili (si lazima)",
  advocateFileReference: "Nambari ya faili ya wakili au kampuni (si lazima)",
  feeArrangement: "Mlikubaliana vipi kuhusu malipo? (si lazima)",
  workDescription: "Wakili alikubali kufanya kazi gani ya kisheria? (si lazima)",
  courtName: "Mahakama au baraza (ikiwa linahusika)",
  courtFileNumber: "Nambari ya faili ya mahakama au kesi (ikiwa unaijua)",
  complaintDescription: "Nini kilitokea?",
  complaintHelp: "Tumia maneno yako mwenyewe. Si lazima utumie maneno ya kisheria. Taja tarehe au kiasi ikiwa unakijua.",
  remediesLegend: "Ungependa Tume ikusaidie kwa jambo gani?",
  remedies: [
    { value: "RETURN_FILE", label: "Kurudishiwa faili au nyaraka zangu" },
    { value: "COMMUNICATION", label: "Kuboresha mawasiliano" },
    { value: "APOLOGY", label: "Kupokea pole" },
    { value: "FEES", label: "Kusaidiwa kutatua mgogoro wa malipo" },
    { value: "OTHER", label: "Jambo lingine" },
  ],
  otherRemedy: "Eleza jambo lingine ungependa lifanyike",
  requestedAmount: "Kiasi kinachohusika, ikiwa kipo (si lazima)",
  documentsLegend: "Una nakala gani za nyaraka za kusaidia?",
  documents: [
    { value: "identity", label: "Nakala ya kitambulisho, pasipoti au leseni" },
    { value: "payment", label: "Risiti au uthibitisho wa malipo" },
    { value: "bank", label: "Taarifa ya M-Pesa au benki" },
    { value: "cheque", label: "Nakala ya hundi" },
    { value: "correspondence", label: "Barua, ujumbe au barua pepe" },
    { value: "agreement", label: "Makubaliano ya malipo au mkataba" },
    { value: "court", label: "Nyaraka za mahakama" },
  ],
  copiesOnly: "Toa nakala, si nyaraka za asili zisizoweza kubadilishwa. Onyesho hili halipakii nyaraka.",
  review: "Kagua majibu yako",
  filingAs: "Anayewasilisha",
  forAnother: "Nawasilisha kwa niaba ya mtu mwingine",
  representedPerson: "Mtu ninayemwakilisha",
  authorization: "Barua ya idhini iliyoandikwa",
  available: "Ninayo",
  notRecorded: "Haijawekwa",
  applicant: "Mwombaji",
  advocate: "Wakili",
  legalMatter: "Jambo la kisheria",
  requestedRemedy: "Jambo linaloombwa",
  evidence: "Nakala za nyaraka",
  noSelection: "Hakuna kilichochaguliwa",
  amount: "Kiasi",
  back: "Rudi nyuma",
  continue: "Endelea",
  reviewButton: "Kagua majibu",
  finish: "Maliza onyesho",
  restart: "Anza tena",
  errorName: "Jina lako linahitajika.",
  errorRepresentedName: "Andika jina la mtu unayemwakilisha.",
  errorAdvocate: "Jina la wakili linahitajika.",
  errorDescription: "Tafadhali eleza kilichotokea.",
  errorRemedy: "Chagua angalau jambo moja ungependa kusaidiwa.",
  errorOtherRemedy: "Eleza jambo lingine unaloomba.",
  fixAnswer: "Nenda kwenye jibu linalohitaji kurekebishwa",
  previewComplete: "Onyesho limekamilika",
  notSubmitted: "Majibu yako hayakutumwe wala kuhifadhiwa. Onyesho hili haliwasilishi malalamiko.",
  startAgain: "Anza onyesho lingine",
} as const;

function TextField({
  id,
  label,
  value,
  onChange,
  type = "text",
  help,
  invalid,
}: {
  id: string;
  label: string;
  value: string;
  onChange: (value: string) => void;
  type?: string;
  help?: string;
  invalid: boolean;
}) {
  const helpId = help ? `${id}-help` : undefined;
  return (
    <div className="space-y-1">
      <label htmlFor={id} className="block font-medium">
        {label}
      </label>
      {type === "textarea" ? (
        <textarea
          id={id}
          className="input min-h-32 w-full"
          value={value}
          onChange={(event) => onChange(event.target.value)}
          aria-invalid={invalid || undefined}
          aria-describedby={invalid ? "intake-error" : helpId}
        />
      ) : (
        <input
          id={id}
          className="input w-full"
          type={type}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          aria-invalid={invalid || undefined}
          aria-describedby={invalid ? "intake-error" : helpId}
        />
      )}
      {help && (
        <p id={helpId} className="text-sm text-slate-600">
          {help}
        </p>
      )}
    </div>
  );
}

export function ComplaintNew() {
  const [language, setLanguage] = React.useState<Language>("en");
  const [step, setStep] = React.useState(0);
  const [furthestStep, setFurthestStep] = React.useState(0);
  const [values, setValues] = React.useState<IntakeValues>(INITIAL_VALUES);
  const [validationError, setValidationError] =
    React.useState<ValidationError | null>(null);
  const [finished, setFinished] = React.useState(false);
  const headingRef = React.useRef<HTMLHeadingElement>(null);
  const errorRef = React.useRef<HTMLDivElement>(null);
  const previousStepRef = React.useRef(step);
  const copy = language === "sw" ? SW : EN;
  const remedies = language === "sw" ? SW.remedies : EN.remedies;
  const documents = language === "sw" ? SW.documents : EN.documents;

  React.useEffect(() => {
    const oldLanguage = document.documentElement.lang;
    document.documentElement.lang = language === "sw" ? "sw-KE" : "en-KE";
    return () => {
      document.documentElement.lang = oldLanguage;
    };
  }, [language]);

  React.useEffect(() => {
    if (previousStepRef.current !== step || finished) {
      headingRef.current?.focus();
      previousStepRef.current = step;
    }
  }, [step, finished]);

  React.useEffect(() => {
    if (validationError) errorRef.current?.focus();
  }, [validationError]);

  function setValue<K extends keyof IntakeValues>(
    key: K,
    value: IntakeValues[K],
  ) {
    setValues((current) => ({ ...current, [key]: value }));
    setValidationError(null);
  }

  function showError(fieldId: string, message: string) {
    setValidationError({ fieldId, message });
  }

  function continueToNextStep() {
    if (step === 0) {
      if (!values.filerName.trim()) {
        showError("filer-name", copy.errorName);
        return;
      }
      if (
        values.filingForSomeoneElse &&
        !values.representedPersonName.trim()
      ) {
        showError("represented-person-name", copy.errorRepresentedName);
        return;
      }
    }
    if (step === 1 && !values.advocateName.trim()) {
      showError("advocate-name", copy.errorAdvocate);
      return;
    }
    if (step === 2 && !values.complaintDescription.trim()) {
      showError("complaint-description", copy.errorDescription);
      return;
    }
    if (step === 3 && values.remedies.length === 0) {
      showError("remedies", copy.errorRemedy);
      return;
    }
    if (
      step === 3 &&
      values.remedies.includes("OTHER") &&
      !values.otherRemedy.trim()
    ) {
      showError("other-remedy", copy.errorOtherRemedy);
      return;
    }
    setValidationError(null);
    setStep((current) => {
      const nextStep = current + 1;
      setFurthestStep((furthest) => Math.max(furthest, nextStep));
      return nextStep;
    });
  }

  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (step === 5) {
      setFurthestStep(6);
      setFinished(true);
      return;
    }
    continueToNextStep();
  }

  function restart() {
    setValues(INITIAL_VALUES);
    setStep(0);
    setFurthestStep(0);
    setFinished(false);
    setValidationError(null);
  }

  function toggleValue(
    field: "remedies" | "documents",
    value: string,
  ) {
    const selected = values[field];
    setValue(
      field,
      selected.includes(value)
        ? selected.filter((item) => item !== value)
        : [...selected, value],
    );
  }

  function renderApplicantStep() {
    return (
      <div className="space-y-5">
        <TextField
          id="filer-name"
          label={copy.filerName}
          value={values.filerName}
          onChange={(value) => setValue("filerName", value)}
          help={copy.filerNameHelp}
          invalid={validationError?.fieldId === "filer-name"}
        />
        <TextField
          id="filer-id"
          label={copy.filerId}
          value={values.filerId}
          onChange={(value) => setValue("filerId", value)}
          invalid={false}
        />
        <TextField
          id="applicant-email"
          label={copy.email}
          type="email"
          value={values.email}
          onChange={(value) => setValue("email", value)}
          invalid={false}
        />
        <TextField
          id="applicant-phone"
          label={copy.phone}
          type="tel"
          value={values.phone}
          onChange={(value) => setValue("phone", value)}
          invalid={false}
        />
        <label className="flex items-start gap-3">
          <input
            id="filing-for-someone-else"
            type="checkbox"
            checked={values.filingForSomeoneElse}
            onChange={(event) =>
              setValue("filingForSomeoneElse", event.target.checked)
            }
          />
          <span>{copy.filingForSomeoneElse}</span>
        </label>
        {values.filingForSomeoneElse && (
          <div className="space-y-4 rounded border border-slate-200 p-4">
            <TextField
              id="represented-person-name"
              label={copy.representedPersonName}
              value={values.representedPersonName}
              onChange={(value) => setValue("representedPersonName", value)}
              invalid={
                validationError?.fieldId === "represented-person-name"
              }
            />
            <label className="flex items-start gap-3">
              <input
                id="authorization-available"
                type="checkbox"
                checked={values.authorizationAvailable}
                onChange={(event) =>
                  setValue("authorizationAvailable", event.target.checked)
                }
              />
              <span>{copy.authorizationAvailable}</span>
            </label>
          </div>
        )}
      </div>
    );
  }

  function renderAdvocateStep() {
    return (
      <div className="space-y-5">
        <TextField
          id="advocate-name"
          label={copy.advocateName}
          value={values.advocateName}
          onChange={(value) => setValue("advocateName", value)}
          help={copy.advocateNameHelp}
          invalid={validationError?.fieldId === "advocate-name"}
        />
        <TextField
          id="firm-name"
          label={copy.firmName}
          value={values.firmName}
          onChange={(value) => setValue("firmName", value)}
          invalid={false}
        />
        <TextField
          id="first-contact-date"
          label={copy.firstContactDate}
          type="date"
          value={values.firstContactDate}
          onChange={(value) => setValue("firstContactDate", value)}
          invalid={false}
        />
        <TextField
          id="last-contact-date"
          label={copy.lastContactDate}
          type="date"
          value={values.lastContactDate}
          onChange={(value) => setValue("lastContactDate", value)}
          invalid={false}
        />
        <TextField
          id="advocate-file-reference"
          label={copy.advocateFileReference}
          value={values.advocateFileReference}
          onChange={(value) => setValue("advocateFileReference", value)}
          invalid={false}
        />
        <TextField
          id="fee-arrangement"
          label={copy.feeArrangement}
          value={values.feeArrangement}
          onChange={(value) => setValue("feeArrangement", value)}
          invalid={false}
        />
      </div>
    );
  }

  function renderMatterStep() {
    return (
      <div className="space-y-5">
        <TextField
          id="work-description"
          label={copy.workDescription}
          value={values.workDescription}
          onChange={(value) => setValue("workDescription", value)}
          invalid={false}
        />
        <TextField
          id="court-name"
          label={copy.courtName}
          value={values.courtName}
          onChange={(value) => setValue("courtName", value)}
          invalid={false}
        />
        <TextField
          id="court-file-number"
          label={copy.courtFileNumber}
          value={values.courtFileNumber}
          onChange={(value) => setValue("courtFileNumber", value)}
          invalid={false}
        />
        <TextField
          id="complaint-description"
          label={copy.complaintDescription}
          type="textarea"
          value={values.complaintDescription}
          onChange={(value) => setValue("complaintDescription", value)}
          help={copy.complaintHelp}
          invalid={validationError?.fieldId === "complaint-description"}
        />
      </div>
    );
  }

  function renderRemedyStep() {
    return (
      <div className="space-y-5">
        <fieldset
          id="remedies"
          tabIndex={-1}
          aria-describedby={
            validationError?.fieldId === "remedies"
              ? "intake-error"
              : undefined
          }
        >
          <legend className="mb-3 font-semibold">{copy.remediesLegend}</legend>
          <div className="space-y-3">
            {remedies.map((remedy) => (
              <label
                key={remedy.value}
                className="flex items-start gap-3 rounded border border-slate-200 p-3"
              >
                <input
                  type="checkbox"
                  checked={values.remedies.includes(remedy.value)}
                  onChange={() => toggleValue("remedies", remedy.value)}
                />
                <span>{remedy.label}</span>
              </label>
            ))}
          </div>
        </fieldset>
        {values.remedies.includes("OTHER") && (
          <TextField
            id="other-remedy"
            label={copy.otherRemedy}
            value={values.otherRemedy}
            onChange={(value) => setValue("otherRemedy", value)}
            invalid={validationError?.fieldId === "other-remedy"}
          />
        )}
        <TextField
          id="requested-amount"
          label={copy.requestedAmount}
          value={values.requestedAmount}
          onChange={(value) => setValue("requestedAmount", value)}
          invalid={false}
        />
      </div>
    );
  }

  function renderDocumentsStep() {
    return (
      <div className="space-y-5">
        <fieldset>
          <legend className="mb-3 font-semibold">{copy.documentsLegend}</legend>
          <div className="space-y-3">
            {documents.map((document) => (
              <label
                key={document.value}
                className="flex items-start gap-3 rounded border border-slate-200 p-3"
              >
                <input
                  type="checkbox"
                  checked={values.documents.includes(document.value)}
                  onChange={() => toggleValue("documents", document.value)}
                />
                <span>{document.label}</span>
              </label>
            ))}
          </div>
        </fieldset>
        <p className="rounded border border-amber-300 bg-amber-50 p-4 text-amber-950">
          {copy.copiesOnly}
        </p>
      </div>
    );
  }

  function display(value: string) {
    return value.trim() || copy.notRecorded;
  }

  function renderReview() {
    const selectedRemedies = remedies
      .filter((remedy) => values.remedies.includes(remedy.value))
      .map((remedy) => remedy.label);
    const selectedDocuments = documents
      .filter((document) => values.documents.includes(document.value))
      .map((document) => document.label);

    return (
      <div className="space-y-6">
        <section aria-labelledby="review-applicant">
          <h3 id="review-applicant" className="font-semibold">{copy.applicant}</h3>
          <dl className="grid gap-2 sm:grid-cols-2">
            <div><dt className="font-medium">{copy.filingAs}</dt><dd>{display(values.filerName)}</dd></div>
            <div><dt className="font-medium">{copy.filerId}</dt><dd>{display(values.filerId)}</dd></div>
            <div><dt className="font-medium">{copy.email}</dt><dd>{display(values.email)}</dd></div>
            <div><dt className="font-medium">{copy.phone}</dt><dd>{display(values.phone)}</dd></div>
            {values.filingForSomeoneElse && (
              <>
                <div><dt className="font-medium">{copy.representedPerson}</dt><dd>{display(values.representedPersonName)}</dd></div>
                <div><dt className="font-medium">{copy.authorization}</dt><dd>{values.authorizationAvailable ? copy.available : copy.notRecorded}</dd></div>
              </>
            )}
          </dl>
        </section>
        <section aria-labelledby="review-advocate">
          <h3 id="review-advocate" className="font-semibold">{copy.advocate}</h3>
          <dl className="grid gap-2 sm:grid-cols-2">
            <div><dt className="font-medium">{copy.advocateName}</dt><dd>{display(values.advocateName)}</dd></div>
            <div><dt className="font-medium">{copy.firmName}</dt><dd>{display(values.firmName)}</dd></div>
            <div><dt className="font-medium">{copy.firstContactDate}</dt><dd>{display(values.firstContactDate)}</dd></div>
            <div><dt className="font-medium">{copy.lastContactDate}</dt><dd>{display(values.lastContactDate)}</dd></div>
            <div><dt className="font-medium">{copy.advocateFileReference}</dt><dd>{display(values.advocateFileReference)}</dd></div>
            <div><dt className="font-medium">{copy.feeArrangement}</dt><dd>{display(values.feeArrangement)}</dd></div>
          </dl>
        </section>
        <section aria-labelledby="review-matter">
          <h3 id="review-matter" className="font-semibold">{copy.legalMatter}</h3>
          <dl className="grid gap-2">
            <div><dt className="font-medium">{copy.workDescription}</dt><dd>{display(values.workDescription)}</dd></div>
            <div><dt className="font-medium">{copy.courtName}</dt><dd>{display(values.courtName)}</dd></div>
            <div><dt className="font-medium">{copy.courtFileNumber}</dt><dd>{display(values.courtFileNumber)}</dd></div>
            <div><dt className="font-medium">{copy.complaintDescription}</dt><dd className="whitespace-pre-wrap">{display(values.complaintDescription)}</dd></div>
          </dl>
        </section>
        <section aria-labelledby="review-remedy">
          <h3 id="review-remedy" className="font-semibold">{copy.requestedRemedy}</h3>
          <p>{selectedRemedies.join(", ") || copy.noSelection}</p>
          {values.otherRemedy && <p>{values.otherRemedy}</p>}
          <p>{copy.amount}: {display(values.requestedAmount)}</p>
        </section>
        <section aria-labelledby="review-documents">
          <h3 id="review-documents" className="font-semibold">{copy.evidence}</h3>
          <ul className="list-disc pl-6">
            {selectedDocuments.length > 0
              ? selectedDocuments.map((document) => <li key={document}>{document}</li>)
              : <li>{copy.noSelection}</li>}
          </ul>
          <p className="mt-2">{copy.copiesOnly}</p>
        </section>
      </div>
    );
  }

  const applicationProgress = (allComplete: boolean) => (
    <section aria-label={copy.applicationProgress} className="rounded-lg border border-slate-200 bg-white p-4">
      <ol className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
        {copy.stepNames.map((name, index) => {
          const completed = allComplete || index < furthestStep;
          const current = !allComplete && index === step;
          return (
            <li
              key={name}
              className={[
                "flex min-h-20 items-start gap-2 rounded-md border p-3",
                completed
                  ? "border-green-700 bg-green-50 text-green-950"
                  : current
                    ? "border-teal-700 bg-teal-50 text-teal-950"
                    : "border-slate-300 bg-slate-50 text-slate-600",
              ].join(" ")}
              aria-current={current ? "step" : undefined}
            >
              {completed ? (
                <CheckCircle2
                  className="mt-0.5 shrink-0 text-green-700"
                  size={18}
                  aria-hidden="true"
                />
              ) : (
                <span
                  className="flex h-[18px] w-[18px] shrink-0 items-center justify-center rounded-full border border-current text-xs"
                  aria-hidden="true"
                >
                  {index + 1}
                </span>
              )}
              <span className="min-w-0">
                <span className="block text-sm font-medium">{name}</span>
                <span className="mt-1 block text-xs">
                  {completed
                    ? copy.completed
                    : current
                      ? copy.current
                      : copy.notStarted}
                </span>
              </span>
            </li>
          );
        })}
      </ol>
    </section>
  );

  if (finished) {
    return (
      <main id="main" className="mx-auto w-full max-w-3xl space-y-6">
        <h1 ref={headingRef} tabIndex={-1} className="text-2xl font-bold text-navy-900">
          {copy.previewComplete}
        </h1>
        {applicationProgress(true)}
        <p role="status" className="rounded border border-amber-300 bg-amber-50 p-4 text-amber-950">
          {copy.notSubmitted}
        </p>
        <button type="button" className="btn btn--secondary" onClick={restart}>
          {copy.startAgain}
        </button>
      </main>
    );
  }

  const stepContent = [
    renderApplicantStep(),
    renderAdvocateStep(),
    renderMatterStep(),
    renderRemedyStep(),
    renderDocumentsStep(),
    renderReview(),
  ];
  const stepName = copy.stepNames[step];

  return (
    <main id="main" className="mx-auto w-full max-w-3xl space-y-6">
      <a className="skip-link" href="#intake-step-heading">
        {copy.skipToForm}
      </a>
      <form aria-label={copy.title} noValidate onSubmit={handleSubmit}>
      <header className="space-y-3">
        <h1 className="text-2xl font-bold text-navy-900">{copy.title}</h1>
        <p>{copy.intro}</p>
        <fieldset className="rounded border border-slate-300 p-4">
          <legend className="px-1 font-semibold">{copy.languageLabel}</legend>
          <div className="flex flex-wrap gap-4">
            <label className="flex items-center gap-2">
              <input
                type="radio"
                name="intake-language"
                value="en"
                checked={language === "en"}
                onChange={() => setLanguage("en")}
              />
              {copy.english}
            </label>
            <label className="flex items-center gap-2">
              <input
                type="radio"
                name="intake-language"
                value="sw"
                checked={language === "sw"}
                onChange={() => setLanguage("sw")}
              />
              {copy.kiswahili}
            </label>
          </div>
        </fieldset>
        <p className="rounded border border-amber-300 bg-amber-50 p-4 text-amber-950">
          {copy.demoNotice}
        </p>
        {language === "sw" && (
          <p className="text-sm text-slate-600">{copy.unofficialTranslation}</p>
        )}
      </header>

      {applicationProgress(false)}

      <section aria-label={copy.progress} className="space-y-2">
        <p role="status" aria-live="polite" aria-atomic="true">
          {copy.step(step + 1, stepName)}
        </p>
        <progress
          className="w-full"
          value={step + 1}
          max={6}
          aria-label={copy.progress}
        />
      </section>

      {validationError && (
        <div
          ref={errorRef}
          role="alert"
          aria-labelledby="intake-error"
          tabIndex={-1}
          className="rounded border border-red-700 bg-red-50 p-4 text-red-950"
        >
          <p id="intake-error" className="font-semibold">{validationError.message}</p>
          <a
            href={`#${validationError.fieldId}`}
            className="underline"
            onClick={(event) => {
              event.preventDefault();
              document.getElementById(validationError.fieldId)?.focus();
            }}
          >
            {copy.fixAnswer}
          </a>
        </div>
      )}

      <section className="rounded-lg border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
        <h2
          id="intake-step-heading"
          ref={headingRef}
          tabIndex={-1}
          className="mb-5 text-xl font-bold text-navy-900"
        >
          {stepName}
        </h2>
        {step === 5 && (
          <p className="mb-5 text-slate-700">
            {language === "sw"
              ? "Kagua majibu yako. Bado hayajatumwa wala kuhifadhiwa."
              : "Check your answers. They have not been sent or saved."}
          </p>
        )}
        <div className="space-y-5">{stepContent[step]}</div>
      </section>

      <nav aria-label={language === "sw" ? "Hatua za fomu" : "Form steps"} className="flex flex-wrap justify-between gap-3">
        <button
          type="button"
          className="btn btn--secondary"
          onClick={() => {
            setValidationError(null);
            setStep((current) => Math.max(0, current - 1));
          }}
          disabled={step === 0}
        >
          {copy.back}
        </button>
        {step < 5 ? (
          <button type="submit" className="btn btn--primary">
            {step === 4 ? copy.reviewButton : copy.continue}
          </button>
        ) : (
          <button type="submit" className="btn btn--primary">
            {copy.finish}
          </button>
        )}
      </nav>
      </form>
    </main>
  );
}
