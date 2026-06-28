import { useState, useEffect, type FormEvent } from 'react';
import {
  User as UserIcon,
  Mail,
  Lock,
  Save,
  Shield,
  Eye,
  EyeOff,
  Check,
  AlertCircle,
  Calendar,
  Loader2,
} from 'lucide-react';
import Layout from '@/components/Layout';
import { useAuth } from '@/hooks/useAuth';
import { updateProfile, getMe } from '@/api/auth';
import type { User } from '@/types/user';

type MessageType = { type: 'success' | 'error'; text: string };

const MIN_PASSWORD_LENGTH = 8;

/** Build display initials from a user's full name or email. */
function getInitials(name: string | null, email: string): string {
  if (name) {
    const parts = name.trim().split(/\s+/).filter(Boolean);
    if (parts.length >= 2) {
      return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
    }
    return name.charAt(0).toUpperCase();
  }
  return email.charAt(0).toUpperCase();
}

/** Format an ISO date string into a human-readable "Month Day, Year" string. */
function formatMemberSince(dateStr: string): string {
  const d = new Date(dateStr);
  if (Number.isNaN(d.getTime())) return '—';
  return d.toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  });
}

/** Inline banner shown beneath a form to communicate success or error. */
function FormMessage({ message }: { message: MessageType | null }) {
  if (!message) return null;
  const isError = message.type === 'error';
  return (
    <div
      className={`flex items-start gap-2 rounded-lg p-3 text-sm transition-smooth ${
        isError
          ? 'bg-destructive/10 text-destructive border border-destructive/30'
          : 'bg-primary/10 text-primary border border-primary/30'
      }`}
      role={isError ? 'alert' : 'status'}
    >
      {isError ? (
        <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
      ) : (
        <Check className="w-4 h-4 flex-shrink-0 mt-0.5" />
      )}
      <span>{message.text}</span>
    </div>
  );
}

interface PasswordFieldProps {
  id: string;
  label: string;
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  autoComplete: string;
  show: boolean;
  onToggleShow: () => void;
  error?: string;
}

function PasswordField({
  id,
  label,
  value,
  onChange,
  placeholder,
  autoComplete,
  show,
  onToggleShow,
  error,
}: PasswordFieldProps) {
  return (
    <div>
      <label htmlFor={id} className="block text-sm font-medium text-foreground mb-1.5">
        {label}
      </label>
      <div className="relative">
        <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground pointer-events-none" />
        <input
          id={id}
          type={show ? 'text' : 'password'}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder}
          autoComplete={autoComplete}
          className={`w-full rounded-lg bg-input border-border pl-9 pr-10 py-2.5 text-sm text-foreground placeholder:text-muted-foreground/60 transition-smooth focus:outline-none focus:ring-2 focus:ring-ring ${
            error ? 'border-destructive' : 'border'
          }`}
        />
        <button
          type="button"
          onClick={onToggleShow}
          className="absolute right-3 top-1/2 -translate-y-1/2 p-1 text-muted-foreground hover:text-foreground transition-smooth"
          aria-label={show ? `Hide ${label.toLowerCase()}` : `Show ${label.toLowerCase()}`}
          tabIndex={-1}
        >
          {show ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
        </button>
      </div>
      {error && <p className="mt-1 text-xs text-destructive">{error}</p>}
    </div>
  );
}

export default function ProfilePage() {
  const { user } = useAuth();
  // Local copy of the user so we can reflect updates immediately even though
  // useAuth does not expose a setUser function.
  const [localUser, setLocalUser] = useState<User | null>(user);

  // Keep the local user in sync if the auth context user changes (e.g. on a
  // fresh page load once getMe resolves).
  useEffect(() => {
    setLocalUser(user);
  }, [user]);

  // ---- Edit profile (full name) form ----
  const [fullName, setFullName] = useState(user?.full_name || '');
  const [savingName, setSavingName] = useState(false);
  const [nameMessage, setNameMessage] = useState<MessageType | null>(null);

  // ---- Change password form ----
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showCurrent, setShowCurrent] = useState(false);
  const [showNew, setShowNew] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [savingPassword, setSavingPassword] = useState(false);
  const [passwordMessage, setPasswordMessage] = useState<MessageType | null>(null);

  const displayName = localUser?.full_name || localUser?.email?.split('@')[0] || 'User';
  const initials = getInitials(localUser?.full_name ?? null, localUser?.email || '');
  const memberSince = localUser?.created_at ? formatMemberSince(localUser.created_at) : '—';

  // Whether the name has actually changed from what is stored.
  const nameChanged = fullName.trim() !== (localUser?.full_name || '').trim();

  // Live validation for the confirm-password field.
  const confirmError =
    confirmPassword.length > 0 && newPassword !== confirmPassword
      ? 'Passwords do not match'
      : undefined;

  const canSubmitName = nameChanged && fullName.trim().length > 0 && !savingName;

  const handleSaveName = async () => {
    if (!canSubmitName) return;
    setSavingName(true);
    setNameMessage(null);
    try {
      const updated = await updateProfile({ full_name: fullName.trim() });
      setLocalUser(updated);
      // Refresh the canonical user data from the backend to stay consistent.
      try {
        const fresh = await getMe();
        setLocalUser(fresh);
      } catch {
        // Non-fatal: we already have the updated user from updateProfile.
      }
      setNameMessage({ type: 'success', text: 'Your name has been updated successfully.' });
    } catch (err) {
      const message =
        err instanceof Error ? err.message : 'Failed to update your name. Please try again.';
      setNameMessage({ type: 'error', text: message });
    } finally {
      setSavingName(false);
    }
  };

  const handleChangePassword = async (e: FormEvent) => {
    e.preventDefault();
    setPasswordMessage(null);

    if (!currentPassword || !newPassword || !confirmPassword) {
      setPasswordMessage({ type: 'error', text: 'Please fill in all password fields.' });
      return;
    }
    if (newPassword.length < MIN_PASSWORD_LENGTH) {
      setPasswordMessage({
        type: 'error',
        text: `New password must be at least ${MIN_PASSWORD_LENGTH} characters long.`,
      });
      return;
    }
    if (newPassword !== confirmPassword) {
      setPasswordMessage({ type: 'error', text: 'Passwords do not match.' });
      return;
    }

    setSavingPassword(true);
    try {
      await updateProfile({
        current_password: currentPassword,
        new_password: newPassword,
      });
      // Refresh user data to keep local state in sync.
      try {
        const fresh = await getMe();
        setLocalUser(fresh);
      } catch {
        // Non-fatal: password update already succeeded.
      }
      setPasswordMessage({ type: 'success', text: 'Your password has been changed successfully.' });
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
    } catch (err) {
      const message =
        err instanceof Error
          ? err.message
          : 'Failed to change your password. Please try again.';
      setPasswordMessage({ type: 'error', text: message });
    } finally {
      setSavingPassword(false);
    }
  };

  return (
    <Layout>
      <div className="p-4 sm:p-6 lg:p-8 max-w-4xl mx-auto animate-fade-in">
        {/* Page header */}
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-foreground">Profile</h1>
          <p className="text-sm text-muted-foreground mt-1">
            View and manage your account information and security settings.
          </p>
        </div>

        <div className="space-y-6">
          {/* Profile header card */}
          <section className="bg-card text-card-foreground border border-border rounded-xl card-shadow-lg overflow-hidden">
            <div className="h-20 gradient-bg" />
            <div className="px-6 pb-6">
              <div className="flex flex-col sm:flex-row sm:items-end gap-4 -mt-10">
                <div className="w-20 h-20 rounded-full gradient-bg flex items-center justify-center text-white text-2xl font-bold border-4 border-card flex-shrink-0">
                  {initials}
                </div>
                <div className="flex-1 min-w-0 sm:pb-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="text-xl font-semibold text-foreground truncate">
                      {displayName}
                    </h2>
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-primary/10 text-primary text-xs font-medium capitalize">
                      <Shield className="w-3 h-3" />
                      {localUser?.role || 'user'}
                    </span>
                  </div>
                  <p className="text-sm text-muted-foreground truncate mt-0.5">
                    {localUser?.email}
                  </p>
                </div>
              </div>

              <div className="mt-5 flex flex-wrap gap-x-6 gap-y-2">
                <div className="flex items-center gap-2 text-sm text-muted-foreground">
                  <Calendar className="w-4 h-4" />
                  <span>Member since {memberSince}</span>
                </div>
                <div className="flex items-center gap-2 text-sm text-muted-foreground">
                  <Mail className="w-4 h-4" />
                  <span className="truncate">{localUser?.email}</span>
                </div>
              </div>
            </div>
          </section>

          {/* Edit profile card */}
          <section className="bg-card text-card-foreground border border-border rounded-xl card-shadow p-6">
            <div className="flex items-center gap-3 mb-5">
              <div className="flex items-center justify-center w-10 h-10 rounded-lg bg-primary/10 text-primary">
                <UserIcon className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-base font-semibold text-foreground">Edit profile</h2>
                <p className="text-xs text-muted-foreground mt-0.5">
                  Update your personal information.
                </p>
              </div>
            </div>

            <div className="space-y-4">
              {/* Full name */}
              <div>
                <label htmlFor="full-name" className="block text-sm font-medium text-foreground mb-1.5">
                  Full name
                </label>
                <div className="relative">
                  <UserIcon className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground pointer-events-none" />
                  <input
                    id="full-name"
                    type="text"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Enter your full name"
                    className="w-full rounded-lg bg-input border border-border pl-9 pr-3 py-2.5 text-sm text-foreground placeholder:text-muted-foreground/60 transition-smooth focus:outline-none focus:ring-2 focus:ring-ring"
                  />
                </div>
              </div>

              {/* Email (read-only) */}
              <div>
                <label htmlFor="email" className="block text-sm font-medium text-foreground mb-1.5">
                  Email address
                </label>
                <div className="relative">
                  <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground pointer-events-none" />
                  <input
                    id="email"
                    type="email"
                    value={localUser?.email || ''}
                    readOnly
                    aria-readonly
                    className="w-full rounded-lg bg-secondary border border-border pl-9 pr-3 py-2.5 text-sm text-muted-foreground cursor-not-allowed"
                  />
                </div>
                <p className="mt-1 text-xs text-muted-foreground">
                  Email cannot be changed.
                </p>
              </div>

              <FormMessage message={nameMessage} />

              <div className="flex justify-end">
                <button
                  type="button"
                  onClick={handleSaveName}
                  disabled={!canSubmitName}
                  className="inline-flex items-center gap-2 rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed px-4 py-2.5 text-sm font-medium transition-smooth focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2 focus:ring-offset-background"
                >
                  {savingName ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Saving...
                    </>
                  ) : (
                    <>
                      <Save className="w-4 h-4" />
                      Save changes
                    </>
                  )}
                </button>
              </div>
            </div>
          </section>

          {/* Change password card */}
          <section className="bg-card text-card-foreground border border-border rounded-xl card-shadow p-6">
            <div className="flex items-center gap-3 mb-5">
              <div className="flex items-center justify-center w-10 h-10 rounded-lg bg-primary/10 text-primary">
                <Lock className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-base font-semibold text-foreground">Change password</h2>
                <p className="text-xs text-muted-foreground mt-0.5">
                  Keep your account secure with a strong password.
                </p>
              </div>
            </div>

            <form onSubmit={handleChangePassword} className="space-y-4">
              <PasswordField
                id="current-password"
                label="Current password"
                value={currentPassword}
                onChange={setCurrentPassword}
                placeholder="Enter your current password"
                autoComplete="current-password"
                show={showCurrent}
                onToggleShow={() => setShowCurrent((s) => !s)}
              />
              <PasswordField
                id="new-password"
                label="New password"
                value={newPassword}
                onChange={setNewPassword}
                placeholder={`At least ${MIN_PASSWORD_LENGTH} characters`}
                autoComplete="new-password"
                show={showNew}
                onToggleShow={() => setShowNew((s) => !s)}
              />
              <PasswordField
                id="confirm-password"
                label="Confirm new password"
                value={confirmPassword}
                onChange={setConfirmPassword}
                placeholder="Re-enter your new password"
                autoComplete="new-password"
                show={showConfirm}
                onToggleShow={() => setShowConfirm((s) => !s)}
                error={confirmError}
              />

              <FormMessage message={passwordMessage} />

              <div className="flex justify-end">
                <button
                  type="submit"
                  disabled={savingPassword}
                  className="inline-flex items-center gap-2 rounded-lg bg-primary text-primary-foreground hover:bg-primary/90 disabled:opacity-50 disabled:cursor-not-allowed px-4 py-2.5 text-sm font-medium transition-smooth focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2 focus:ring-offset-background"
                >
                  {savingPassword ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Updating...
                    </>
                  ) : (
                    <>
                      <Shield className="w-4 h-4" />
                      Update password
                    </>
                  )}
                </button>
              </div>
            </form>
          </section>
        </div>
      </div>
    </Layout>
  );
}
