import {
  renderLines,
  renderTemplate,
  type TemplateValues,
} from '../../../common/utils/template.utils';
import type { AppConfigResponse } from '../interfaces/config.interfaces';
import type { Job } from '../types/job.types';

function profileValues(config: AppConfigResponse): TemplateValues {
  const { contact } = config;
  const links = Object.fromEntries(
    contact.links.map((link) => [`links.${link.label}`, link.url]),
  );
  return {
    name: contact.name,
    title: contact.title,
    message_intro: contact.messageIntro,
    resume_url: contact.resumeUrl,
    email: contact.email,
    phone: contact.phone,
    skills_summary: config.skillsSummary,
    ...links,
  };
}

function pluralSuffix(jobs: Job[]): string {
  return jobs.length > 1 ? 's' : '';
}

function assertJobsHaveRequiredFields(jobs: Job[]): void {
  requireField(jobs, (job) => Boolean(job.title), 'job title');
  requireField(jobs, (job) => Boolean(job.companyName), 'company name');
  requireField(
    jobs,
    (job) => Boolean(job.url || job.secondaryUrl || job.officialId),
    'job URL or job ID',
  );
}

function requireField(
  jobs: Job[],
  predicate: (job: Job) => boolean,
  fieldLabel: string,
): void {
  const invalidJobs = jobs.filter((job) => !predicate(job));
  if (invalidJobs.length > 0) {
    const ids = invalidJobs.map((job) => job.id).join(', ');
    throw new Error(
      `Job(s) ${ids} missing required field for message generation: ${fieldLabel}`,
    );
  }
}

function jobIdSuffix(job: Job): string {
  return job.officialId ? ` (ID: ${job.officialId})` : '';
}

function effectiveUrl(job: Job): string | null {
  return job.secondaryUrl || job.url || null;
}

function requireOfficialId(job: Job): string {
  if (!job.officialId) {
    throw new Error(
      `Job ${job.id} is missing both a URL and a job ID for message generation`,
    );
  }
  return job.officialId;
}

function formatJobsList(jobs: Job[]): string {
  const multipleJobs = jobs.length > 1;
  return jobs
    .map((job, index) => {
      const numbering = multipleJobs ? `${index + 1}. ` : '';
      const url = effectiveUrl(job);
      const titleLine = `${numbering}${job.title}${url ? jobIdSuffix(job) : ''}`;
      const locatorLine = url ?? `Job ID: ${requireOfficialId(job)}`;
      return `${titleLine}\n${locatorLine}`;
    })
    .join('\n');
}

function singleJobLine(job: Job): string {
  const url = effectiveUrl(job);
  if (url) {
    return `Job: ${url}${jobIdSuffix(job)}`;
  }
  return `Job ID: ${requireOfficialId(job)}`;
}

function sharedCompanyName(jobs: Job[]): string | null {
  const [first, ...rest] = jobs;
  const allSameCompany = rest.every(
    (job) => job.companyName === first.companyName,
  );
  return allSameCompany ? first.companyName : null;
}

type ShortMessageMode = 'urlAndId' | 'urlOnly' | 'idOnly';

function buildShortReferralJobsBlock(
  jobs: Job[],
  mode: ShortMessageMode,
): string {
  const [firstJob] = jobs;
  const isSingle = jobs.length === 1;

  if (mode === 'idOnly') {
    requireField(jobs, (job) => Boolean(job.officialId), 'job ID');
    return isSingle
      ? `Job ID: ${firstJob.officialId}`
      : `Job IDs: ${jobs.map((job) => job.officialId).join(', ')}`;
  }

  requireField(jobs, (job) => Boolean(effectiveUrl(job)), 'job URL');
  const includeId = mode === 'urlAndId';

  return isSingle
    ? `Job: ${effectiveUrl(firstJob)}${includeId ? jobIdSuffix(firstJob) : ''}`
    : `Jobs:\n${jobs
        .map((job) => `${effectiveUrl(job)}${includeId ? jobIdSuffix(job) : ''}`)
        .join('\n')}`;
}

function buildShortReferralMessage(
  jobs: Job[],
  mode: ShortMessageMode,
  config: AppConfigResponse,
): string {
  const [firstJob] = jobs;

  return renderLines(config.messages.shortReferral.lines, {
    ...profileValues(config),
    job_title: firstJob.title ?? '',
    company_name: firstJob.companyName ?? '',
    jobs_block: buildShortReferralJobsBlock(jobs, mode),
  }).trim();
}

export function getShortReferralMessage(
  jobs: Job[],
  config: AppConfigResponse,
): string {
  if (jobs.length === 0) return '';
  assertJobsHaveRequiredFields(jobs);

  const { maxLength } = config.messages.shortReferral;
  const allHaveUrl = jobs.every((job) => Boolean(effectiveUrl(job)));

  if (allHaveUrl) {
    const withUrlAndId = buildShortReferralMessage(jobs, 'urlAndId', config);
    if (withUrlAndId.length <= maxLength) {
      return withUrlAndId;
    }

    const withUrlOnly = buildShortReferralMessage(jobs, 'urlOnly', config);
    if (withUrlOnly.length <= maxLength) {
      return withUrlOnly;
    }
  }

  return buildShortReferralMessage(jobs, 'idOnly', config);
}

export function getLongReferralMessage(
  jobs: Job[],
  config: AppConfigResponse,
): string {
  if (jobs.length === 0) return '';
  assertJobsHaveRequiredFields(jobs);

  const { longReferral } = config.messages;

  return renderLines(longReferral.lines, {
    ...profileValues(config),
    job_title: jobs[0].title ?? '',
    plural_s: pluralSuffix(jobs),
    company: sharedCompanyName(jobs) ?? longReferral.companyFallback,
    jobs_list: formatJobsList(jobs),
  }).trim();
}

export function getEmailMessage(
  jobs: Job[],
  config: AppConfigResponse,
): string {
  if (jobs.length === 0) return '';
  assertJobsHaveRequiredFields(jobs);

  const { email } = config.messages;
  const isSingle = jobs.length === 1;
  const [firstJob] = jobs;
  const company = sharedCompanyName(jobs);

  const jobValues: TemplateValues = {
    job_title: firstJob.title ?? '',
    company_name: firstJob.companyName ?? '',
    job_count: jobs.length,
    plural_s: pluralSuffix(jobs),
    at_company: company ? ` at ${company}` : '',
  };

  const subject = renderTemplate(
    isSingle ? email.subjectSingle : email.subjectMultiple,
    jobValues,
  );
  const applySentence = renderTemplate(
    isSingle ? email.applySentenceSingle : email.applySentenceMultiple,
    jobValues,
  );

  const jobsBlock = isSingle
    ? singleJobLine(firstJob)
    : `Jobs:\n${formatJobsList(jobs)}`;

  return renderLines(email.lines, {
    ...profileValues(config),
    subject,
    apply_sentence: applySentence,
    jobs_block: jobsBlock,
  }).trim();
}
