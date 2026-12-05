export interface ContactLink {
  label: string;
  url: string;
}

export interface ProfileContact {
  name: string;
  title: string;
  messageIntro: string;
  resumeUrl: string;
  email: string;
  phone: string;
  links: ContactLink[];
}

export interface ShortReferralMessageConfig {
  maxLength: number;
  lines: string[];
}

export interface LongReferralMessageConfig {
  companyFallback: string;
  lines: string[];
}

export interface EmailMessageConfig {
  subjectSingle: string;
  subjectMultiple: string;
  applySentenceSingle: string;
  applySentenceMultiple: string;
  lines: string[];
}

export interface MessagesConfig {
  shortReferral: ShortReferralMessageConfig;
  longReferral: LongReferralMessageConfig;
  email: EmailMessageConfig;
}

export interface AppConfigResponse {
  contact: ProfileContact;
  skillsSummary: string;
  messages: MessagesConfig;
}
