import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  FileText,
  MessageSquare,
  Bot,
  ArrowRight,
  Sparkles,
  CheckCircle2,
  ShieldCheck,
  FolderSearch,
  MessagesSquare,
} from 'lucide-react';
import type { LucideIcon } from 'lucide-react';
import { useAuth } from '@/hooks/useAuth';
import * as docApi from '@/api/documents';
import Layout from '@/components/Layout';
import { DashboardSkeleton } from '@/components/Skeleton';

interface StatCard {
  label: string;
  value: string;
  hint: string;
  icon: LucideIcon;
  to: string;
}

interface Phase {
  number: string;
  title: string;
  description: string;
  current?: boolean;
}

const PHASES: Phase[] = [
  {
    number: '01',
    title: 'Authentication',
    description: 'JWT-based secure login & registration',
  },
  {
    number: '02',
    title: 'Document Management & RAG',
    description: 'Upload, parse & vectorize your knowledge base',
  },
  {
    number: '03',
    title: 'AI Chat',
    description: 'Context-aware conversations over your docs',
  },
  {
    number: '04',
    title: 'AI Agent (LangGraph)',
    description: 'Autonomous reasoning with tools & RAG',
    current: true,
  },
];

export default function DashboardPage() {
  const { user } = useAuth();
  const [docCount, setDocCount] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    docApi
      .listDocuments()
      .then((data) => {
        if (active) setDocCount(data.total);
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const displayName = user?.full_name || user?.email?.split('@')[0] || 'User';
  const initials = displayName.charAt(0).toUpperCase();

  const stats: StatCard[] = [
    {
      label: 'Documents',
      value: String(docCount),
      hint: 'Manage your files',
      icon: FileText,
      to: '/documents',
    },
    {
      label: 'Chat',
      value: 'Ready',
      hint: 'Ask anything',
      icon: MessageSquare,
      to: '/chat',
    },
    {
      label: 'AI Agent',
      value: 'Online',
      hint: 'Autonomous assistant',
      icon: Bot,
      to: '/agent',
    },
  ];

  if (loading) {
    return (
      <Layout>
        <DashboardSkeleton />
      </Layout>
    );
  }

  return (
    <Layout>
      <div className="h-full overflow-y-auto">
        <div className="max-w-7xl mx-auto p-6 lg:p-8 animate-fade-in">
          {/* Welcome section */}
          <div className="bg-card border border-border rounded-xl card-shadow-lg p-6 sm:p-8 mb-6 relative overflow-hidden">
            <div className="absolute top-0 right-0 w-72 h-72 gradient-bg opacity-[0.07] blur-3xl rounded-full pointer-events-none" />
            <div className="relative flex flex-col sm:flex-row sm:items-center gap-5">
              <div className="w-16 h-16 rounded-full gradient-bg flex items-center justify-center text-white text-2xl font-bold flex-shrink-0">
                {initials}
              </div>
              <div className="min-w-0">
                <p className="text-sm text-muted-foreground">Welcome back,</p>
                <h1 className="text-2xl font-bold text-foreground truncate">{displayName}</h1>
                <p className="text-sm text-muted-foreground mt-1 truncate">{user?.email}</p>
              </div>
            </div>
          </div>

          {/* Stats grid */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 sm:gap-6 mb-6">
            {stats.map((stat) => (
              <Link
                key={stat.label}
                to={stat.to}
                className="group bg-card border border-border rounded-xl card-shadow p-6 hover:card-shadow-lg hover:border-primary/30 transition-smooth"
              >
                <div className="flex items-start justify-between">
                  <div className="w-12 h-12 rounded-xl gradient-bg flex items-center justify-center text-white">
                    <stat.icon className="w-6 h-6" />
                  </div>
                  <ArrowRight className="w-5 h-5 text-muted-foreground group-hover:text-primary group-hover:translate-x-0.5 transition-smooth" />
                </div>
                <p className="text-sm text-muted-foreground mt-4">{stat.label}</p>
                <p className="text-2xl font-bold text-foreground mt-1">{stat.value}</p>
                <p className="text-xs text-muted-foreground mt-1">{stat.hint}</p>
              </Link>
            ))}
          </div>

          {/* Feature overview */}
          <div className="bg-card border border-border rounded-xl card-shadow p-6 sm:p-8">
            <div className="flex items-center gap-2 mb-2">
              <div className="w-8 h-8 rounded-lg gradient-bg flex items-center justify-center">
                <Sparkles className="w-4 h-4 text-white" />
              </div>
              <h2 className="text-lg font-semibold text-foreground">Current Phase</h2>
              <span className="ml-1 inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-primary/10 text-primary">
                Phase 4: AI Agent
              </span>
            </div>
            <p className="text-sm text-muted-foreground leading-relaxed max-w-3xl">
              Authentication, document management, RAG, and the AI Agent are now active. The
              agent uses LangGraph to automatically decide between tools (weather, time,
              calculator) and RAG (document search), showing its reasoning process step by step.
            </p>

            {/* Phase timeline */}
            <div className="mt-6 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
              {PHASES.map((phase) => (
                <div
                  key={phase.number}
                  className={`rounded-xl border p-4 transition-smooth ${
                    phase.current
                      ? 'border-primary/40 bg-primary/5'
                      : 'border-border bg-secondary/40'
                  }`}
                >
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-xs font-semibold text-muted-foreground">
                      Phase {phase.number}
                    </span>
                    {phase.current ? (
                      <span className="inline-flex items-center gap-1 text-[10px] font-semibold text-primary">
                        <span className="w-1.5 h-1.5 rounded-full bg-primary animate-pulse" />
                        Active
                      </span>
                    ) : (
                      <CheckCircle2 className="w-4 h-4 text-muted-foreground" />
                    )}
                  </div>
                  <p className="text-sm font-semibold text-foreground">{phase.title}</p>
                  <p className="text-xs text-muted-foreground mt-1">{phase.description}</p>
                </div>
              ))}
            </div>

            {/* Capability highlights */}
            <div className="mt-6 grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div className="flex items-start gap-3 rounded-lg border border-border bg-secondary/40 p-4">
                <ShieldCheck className="w-5 h-5 text-primary flex-shrink-0 mt-0.5" />
                <div>
                  <p className="text-sm font-medium text-foreground">Secure Auth</p>
                  <p className="text-xs text-muted-foreground mt-0.5">JWT tokens & protected routes</p>
                </div>
              </div>
              <div className="flex items-start gap-3 rounded-lg border border-border bg-secondary/40 p-4">
                <FolderSearch className="w-5 h-5 text-primary flex-shrink-0 mt-0.5" />
                <div>
                  <p className="text-sm font-medium text-foreground">RAG Search</p>
                  <p className="text-xs text-muted-foreground mt-0.5">Semantic search over your docs</p>
                </div>
              </div>
              <div className="flex items-start gap-3 rounded-lg border border-border bg-secondary/40 p-4">
                <MessagesSquare className="w-5 h-5 text-primary flex-shrink-0 mt-0.5" />
                <div>
                  <p className="text-sm font-medium text-foreground">AI Chat & Agent</p>
                  <p className="text-xs text-muted-foreground mt-0.5">Conversational + autonomous</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </Layout>
  );
}
