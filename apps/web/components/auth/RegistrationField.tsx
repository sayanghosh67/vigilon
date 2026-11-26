const inputClass =
  "mt-1.5 w-full rounded-xl border border-white/12 bg-[#080A0F] px-3.5 py-2.5 text-sm text-[#F5F5F7] focus:border-[#36D6E7] focus:outline-none";

export function RegistrationField({
  name,
  label,
  type = "text",
  minLength,
  maxLength = 100,
  autoComplete,
}: {
  name: string;
  label: string;
  type?: string;
  minLength?: number;
  maxLength?: number;
  autoComplete?: string;
}) {
  return (
    <label className="block text-xs font-medium text-[#F5F5F7]/80">
      {label}
      <input
        name={name}
        type={type}
        minLength={minLength}
        maxLength={maxLength}
        autoComplete={autoComplete}
        required
        className={inputClass}
      />
    </label>
  );
}
