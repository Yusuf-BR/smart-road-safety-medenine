import { useId, useState } from "react";
import type { ReactNode } from "react";
import { EyeIcon, EyeOffIcon } from "../icons";

interface AuthFieldProps {
  label: string;
  icon: ReactNode;
  value: string;
  onChange: (value: string) => void;
  type?: "text" | "email" | "password";
  autoComplete?: string;
  required?: boolean;
}

/**
 * Input of the sign-in and sign-up pages: icon on the left, placeholder text,
 * and a show / hide button for passwords. The label is read by screen readers.
 */
export function AuthField({ label, icon, value, onChange, type = "text", autoComplete, required }: AuthFieldProps) {
  const id = useId();
  const [visible, setVisible] = useState(false);
  const isPassword = type === "password";

  return (
    <div className="afield">
      <label htmlFor={id} className="sr-only">
        {label}
      </label>
      <span className="afield-icon" aria-hidden="true">
        {icon}
      </span>
      <input
        id={id}
        type={isPassword && visible ? "text" : type}
        value={value}
        placeholder={label}
        autoComplete={autoComplete}
        required={required}
        onChange={(e) => onChange(e.target.value)}
      />
      {isPassword && (
        <button
          type="button"
          className="afield-eye"
          onClick={() => setVisible((v) => !v)}
          aria-pressed={visible}
          aria-label={visible ? "Masquer le mot de passe" : "Afficher le mot de passe"}
        >
          {visible ? <EyeOffIcon size={20} /> : <EyeIcon size={20} />}
        </button>
      )}
    </div>
  );
}
