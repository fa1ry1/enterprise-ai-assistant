import { useState, useEffect, type ReactNode } from 'react';
import {
  Sun,
  Moon,
  Monitor,
  Palette,
  Bell,
  Info,
  Mail,
  Zap,
  Volume2,
  Check,
} from 'lucide-react';
import Layout from '@/components/Layout';
import { useTheme } from '@/contexts/ThemeContext';

type Theme = 'light' | 'dark' | 'system';

interface NotificationSettings {
  emailNotifications: boolean;
  streamingResponses: boolean;
  soundEffects: boolean;
}

const DEFAULT_NOTIFICATIONS: NotificationSettings = {
  emailNotifications: true,
  streamingResponses: true,
  soundEffects: false,
};

const NOTIFICATIONS_STORAGE_KEY = 'settings.notifications';

function loadNotificationSettings(): NotificationSettings {
  try {
    const stored = localStorage.getItem(NOTIFICATIONS_STORAGE_KEY);
    if (stored) {
      return { ...DEFAULT_NOTIFICATIONS, ...JSON.parse(stored) };
    }
  } catch {
    // ignore parse errors and fall back to defaults
  }
  return DEFAULT_NOTIFICATIONS;
}

/** Accessible toggle switch used by the notifications section. */
function Toggle({
  checked,
  onChange,
  'aria-label': ariaLabel,
}: {
  checked: boolean;
  onChange: (value: boolean) => void;
  'aria-label': string;
}) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={ariaLabel}
      onClick={() => onChange(!checked)}
      className={`relative inline-flex h-6 w-11 flex-shrink-0 items-center rounded-full transition-smooth focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2 focus:ring-offset-background ${
        checked ? 'bg-primary' : 'bg-secondary'
      }`}
    >
      <span
        className={`inline-block h-4 w-4 transform rounded-full bg-white shadow-sm transition-smooth ${
          checked ? 'translate-x-6' : 'translate-x-1'
        }`}
      />
    </button>
  );
}

interface ThemeOptionProps {
  value: Theme;
  label: string;
  description: string;
  icon: typeof Sun;
  active: boolean;
  onSelect: (value: Theme) => void;
}

function ThemeOption({ value, label, description, icon: Icon, active, onSelect }: ThemeOptionProps) {
  return (
    <button
      type="button"
      onClick={() => onSelect(value)}
      aria-pressed={active}
      className={`relative flex flex-col items-start gap-2 p-4 rounded-xl border text-left transition-smooth focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2 focus:ring-offset-background ${
        active
          ? 'border-primary bg-primary/5 ring-1 ring-primary'
          : 'border-border bg-card hover:border-primary/50'
      }`}
    >
      <div
        className={`flex items-center justify-center w-10 h-10 rounded-lg transition-smooth ${
          active
            ? 'bg-primary text-primary-foreground'
            : 'bg-secondary text-secondary-foreground'
        }`}
      >
        <Icon className="w-5 h-5" />
      </div>
      <div className="min-w-0">
        <p className="text-sm font-medium text-foreground">{label}</p>
        <p className="text-xs text-muted-foreground mt-0.5">{description}</p>
      </div>
      {active && (
        <span className="absolute top-3 right-3 flex items-center justify-center w-5 h-5 rounded-full bg-primary text-primary-foreground">
          <Check className="w-3 h-3" />
        </span>
      )}
    </button>
  );
}

interface NotificationRowProps {
  icon: typeof Mail;
  title: string;
  description: string;
  checked: boolean;
  onChange: (value: boolean) => void;
}

function NotificationRow({ icon: Icon, title, description, checked, onChange }: NotificationRowProps) {
  return (
    <div className="flex items-center justify-between gap-4 py-3">
      <div className="flex items-center gap-3 min-w-0">
        <div className="flex items-center justify-center w-9 h-9 rounded-lg bg-secondary text-secondary-foreground flex-shrink-0">
          <Icon className="w-4 h-4" />
        </div>
        <div className="min-w-0">
          <p className="text-sm font-medium text-foreground">{title}</p>
          <p className="text-xs text-muted-foreground mt-0.5">{description}</p>
        </div>
      </div>
      <Toggle checked={checked} onChange={onChange} aria-label={title} />
    </div>
  );
}

interface SectionCardProps {
  icon: typeof Palette;
  title: string;
  description: string;
  children: ReactNode;
}

function SectionCard({ icon: Icon, title, description, children }: SectionCardProps) {
  return (
    <section className="bg-card text-card-foreground border border-border rounded-xl card-shadow p-6">
      <div className="flex items-center gap-3 mb-5">
        <div className="flex items-center justify-center w-10 h-10 rounded-lg bg-primary/10 text-primary">
          <Icon className="w-5 h-5" />
        </div>
        <div>
          <h2 className="text-base font-semibold text-foreground">{title}</h2>
          <p className="text-xs text-muted-foreground mt-0.5">{description}</p>
        </div>
      </div>
      {children}
    </section>
  );
}

export default function SettingsPage() {
  const { theme, setTheme } = useTheme();
  const [notifications, setNotifications] = useState<NotificationSettings>(loadNotificationSettings);

  // Persist notification settings to localStorage whenever they change.
  useEffect(() => {
    localStorage.setItem(NOTIFICATIONS_STORAGE_KEY, JSON.stringify(notifications));
  }, [notifications]);

  const updateNotification = (key: keyof NotificationSettings, value: boolean) => {
    setNotifications((prev) => ({ ...prev, [key]: value }));
  };

  const themeOptions: { value: Theme; label: string; description: string; icon: typeof Sun }[] = [
    { value: 'light', label: 'Light', description: 'Bright and clean appearance', icon: Sun },
    { value: 'dark', label: 'Dark', description: 'Easy on the eyes in low light', icon: Moon },
    { value: 'system', label: 'System', description: 'Match your OS setting', icon: Monitor },
  ];

  return (
    <Layout>
      <div className="p-4 sm:p-6 lg:p-8 max-w-4xl mx-auto animate-fade-in">
        {/* Page header */}
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-foreground">Settings</h1>
          <p className="text-sm text-muted-foreground mt-1">
            Manage your appearance, notifications, and application preferences.
          </p>
        </div>

        <div className="space-y-6">
          {/* Appearance section */}
          <SectionCard
            icon={Palette}
            title="Appearance"
            description="Choose how Enterprise AI Assistant looks to you."
          >
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              {themeOptions.map((option) => (
                <ThemeOption
                  key={option.value}
                  value={option.value}
                  label={option.label}
                  description={option.description}
                  icon={option.icon}
                  active={theme === option.value}
                  onSelect={setTheme}
                />
              ))}
            </div>
          </SectionCard>

          {/* Notifications section */}
          <SectionCard
            icon={Bell}
            title="Notifications"
            description="Control how you receive alerts and feedback."
          >
            <div className="divide-y divide-border">
              <NotificationRow
                icon={Mail}
                title="Email notifications"
                description="Receive activity summaries and important alerts by email."
                checked={notifications.emailNotifications}
                onChange={(v) => updateNotification('emailNotifications', v)}
              />
              <NotificationRow
                icon={Zap}
                title="Streaming responses"
                description="Stream AI responses token-by-token as they are generated."
                checked={notifications.streamingResponses}
                onChange={(v) => updateNotification('streamingResponses', v)}
              />
              <NotificationRow
                icon={Volume2}
                title="Sound effects"
                description="Play subtle sounds for completed actions and messages."
                checked={notifications.soundEffects}
                onChange={(v) => updateNotification('soundEffects', v)}
              />
            </div>
          </SectionCard>

          {/* About section */}
          <SectionCard
            icon={Info}
            title="About"
            description="Application information and technology stack."
          >
            <dl className="space-y-3">
              <div className="flex items-center justify-between gap-4">
                <dt className="text-sm text-muted-foreground">Application</dt>
                <dd className="text-sm font-medium text-foreground">Enterprise AI Assistant</dd>
              </div>
              <div className="flex items-center justify-between gap-4">
                <dt className="text-sm text-muted-foreground">Version</dt>
                <dd className="text-sm font-medium text-foreground">1.0.0</dd>
              </div>
              <div className="flex items-center justify-between gap-4">
                <dt className="text-sm text-muted-foreground">Frontend</dt>
                <dd className="text-sm font-medium text-foreground text-right">
                  React, TypeScript, Vite, Tailwind CSS
                </dd>
              </div>
              <div className="flex items-center justify-between gap-4">
                <dt className="text-sm text-muted-foreground">Backend</dt>
                <dd className="text-sm font-medium text-foreground text-right">
                  FastAPI, LangGraph, RAG
                </dd>
              </div>
              <div className="flex items-center justify-between gap-4">
                <dt className="text-sm text-muted-foreground">Theme mode</dt>
                <dd className="text-sm font-medium text-foreground capitalize">{theme}</dd>
              </div>
            </dl>
          </SectionCard>
        </div>
      </div>
    </Layout>
  );
}
