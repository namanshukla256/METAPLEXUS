import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../lib/auth";

export function RegisterPage() {
  const navigate = useNavigate();
  const { register } = useAuth();
  const [form, setForm] = useState({
    name: "",
    organization: "",
    phone: "",
    email: "",
    password: "",
    confirm_password: "",
  });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  function updateField(e) {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");

    if (form.password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }
    if (form.password !== form.confirm_password) {
      setError("Passwords do not match.");
      return;
    }

    setLoading(true);
    try {
      await register(form);
      navigate("/", { replace: true });
    } catch (err) {
      setError(err.message || "Registration failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-shell">
      <div className="auth-card">
        <div className="auth-brand">
          <div className="brand-wordmark">S2A-bio</div>
          <div className="panel-note">Bioinformatics Analysis Platform</div>
        </div>
        <form className="panel stack-grid" onSubmit={handleSubmit}>
          <div className="panel-title">Create Account</div>
          {error && <div className="message-block danger">{error}</div>}
          <label className="field">
            <span className="field-label">Full Name</span>
            <input className="text-input" name="name" value={form.name} onChange={updateField} required autoFocus />
          </label>
          <label className="field">
            <span className="field-label">Organization</span>
            <input className="text-input" name="organization" value={form.organization} onChange={updateField} required />
          </label>
          <label className="field">
            <span className="field-label">Phone</span>
            <input className="text-input" name="phone" type="tel" value={form.phone} onChange={updateField} required />
          </label>
          <label className="field">
            <span className="field-label">Email</span>
            <input className="text-input" name="email" type="email" value={form.email} onChange={updateField} required autoComplete="email" />
          </label>
          <label className="field">
            <span className="field-label">Password</span>
            <input className="text-input" name="password" type="password" value={form.password} onChange={updateField} required autoComplete="new-password" minLength={8} />
          </label>
          <label className="field">
            <span className="field-label">Confirm Password</span>
            <input className="text-input" name="confirm_password" type="password" value={form.confirm_password} onChange={updateField} required autoComplete="new-password" />
          </label>
          <button className="primary-button full-width" type="submit" disabled={loading}>
            {loading ? "Creating account..." : "Create Account"}
          </button>
          <div className="auth-footer">
            Already have an account? <Link to="/login">Sign in</Link>
          </div>
        </form>
      </div>
    </div>
  );
}
