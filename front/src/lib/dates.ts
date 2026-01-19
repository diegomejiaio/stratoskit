/**
 * Date/time utilities with timezone handling.
 *
 * All dates in the database are stored in UTC.
 * Frontend converts UTC → Local timezone for display.
 * Frontend converts Local → UTC for API queries.
 * 
 * Configure your app's default timezone below.
 */

/** 
 * Default timezone for business operations
 * Change this to your target timezone (e.g., 'America/New_York', 'Europe/London')
 */
export const DEFAULT_TZ = process.env.NEXT_PUBLIC_TIMEZONE || 'America/Lima';

/** Default locale for date formatting */
export const DEFAULT_LOCALE = process.env.NEXT_PUBLIC_LOCALE || 'es-PE';

/**
 * Format a UTC date for display in the app's default timezone.
 *
 * @param utcDate - Date in UTC (from API/database)
 * @param options - Intl.DateTimeFormat options
 * @returns Formatted date string in app timezone
 *
 * @example
 * formatDateForDisplay('2025-01-15T19:30:00Z')
 * // Returns: "15/01/2025 14:30" (if DEFAULT_TZ is America/Lima)
 */
export function formatDateForDisplay(
  utcDate: Date | string,
  options: Intl.DateTimeFormatOptions = {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  }
): string {
  const date = typeof utcDate === 'string' ? new Date(utcDate) : utcDate;

  return new Intl.DateTimeFormat(DEFAULT_LOCALE, {
    ...options,
    timeZone: DEFAULT_TZ,
  }).format(date);
}

/**
 * Format a UTC date for display (date only, no time).
 *
 * @param utcDate - Date in UTC
 * @returns Formatted date string "DD/MM/YYYY" in app timezone
 */
export function formatDateOnly(utcDate: Date | string): string {
  return formatDateForDisplay(utcDate, {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
  });
}

/**
 * Convert a local date to UTC for API queries.
 *
 * @param localDate - Date in local time
 * @param timezone - Timezone of the local date (defaults to DEFAULT_TZ)
 * @returns ISO 8601 string in UTC (with Z suffix)
 */
export function toUTCForQuery(localDate: Date, timezone: string = DEFAULT_TZ): string {
  // Create a formatter that outputs ISO parts in the specified timezone
  const formatter = new Intl.DateTimeFormat('en-CA', {
    timeZone: timezone,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false,
  });

  const parts = formatter.formatToParts(localDate);
  const get = (type: Intl.DateTimeFormatPartTypes) =>
    parts.find((p) => p.type === type)?.value ?? '00';

  // Build local datetime string
  const localString = `${get('year')}-${get('month')}-${get('day')}T${get('hour')}:${get('minute')}:${get('second')}`;

  // Get timezone offset and convert to UTC
  const localAsDate = new Date(localString);
  const offsetMs = getTimezoneOffsetMs(timezone, localAsDate);
  const utcDate = new Date(localAsDate.getTime() + offsetMs);

  return utcDate.toISOString();
}

/**
 * Get timezone offset in milliseconds for a given timezone
 */
function getTimezoneOffsetMs(timezone: string, date: Date): number {
  // Get the UTC time
  const utcDate = new Date(date.toLocaleString('en-US', { timeZone: 'UTC' }));
  // Get the time in the target timezone
  const tzDate = new Date(date.toLocaleString('en-US', { timeZone: timezone }));
  return utcDate.getTime() - tzDate.getTime();
}

/**
 * Get UTC range for a full day in the app's timezone.
 * Useful for filtering "all records from day X".
 *
 * @param date - Any date (will use the day it falls on in DEFAULT_TZ)
 * @returns Object with start and end ISO strings in UTC
 */
export function getDayRangeUTC(date: Date): { start: string; end: string } {
  // Get the date components in app timezone
  const formatter = new Intl.DateTimeFormat('en-CA', {
    timeZone: DEFAULT_TZ,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  });

  const parts = formatter.formatToParts(date);
  const get = (type: Intl.DateTimeFormatPartTypes) =>
    parts.find((p) => p.type === type)?.value ?? '01';

  const year = get('year');
  const month = get('month');
  const day = get('day');

  // Start of day (00:00:00) → UTC
  const startLocal = new Date(`${year}-${month}-${day}T00:00:00`);
  const startUTC = new Date(startLocal.getTime() + getTimezoneOffsetMs(DEFAULT_TZ, startLocal));

  // End of day (23:59:59.999) → UTC
  const endLocal = new Date(`${year}-${month}-${day}T23:59:59.999`);
  const endUTC = new Date(endLocal.getTime() + getTimezoneOffsetMs(DEFAULT_TZ, endLocal));

  return {
    start: startUTC.toISOString(),
    end: endUTC.toISOString(),
  };
}

/**
 * Get relative time description (e.g., "2 hours ago").
 *
 * @param utcDate - Date in UTC
 * @returns Relative time string
 */
export function getRelativeTime(utcDate: Date | string): string {
  const date = typeof utcDate === 'string' ? new Date(utcDate) : utcDate;
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMins = Math.floor(diffMs / (1000 * 60));
  const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
  const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

  if (diffMins < 1) return 'just now';
  if (diffMins < 60) return `${diffMins}m ago`;
  if (diffHours < 24) return `${diffHours}h ago`;
  if (diffDays < 7) return `${diffDays}d ago`;

  return formatDateOnly(utcDate);
}

/**
 * Format a UTC date for display in browser's local timezone.
 * Use this for system dates (jobs, logs) where user's local time matters.
 *
 * @param utcDate - Date in UTC (from API/database)
 * @param options - Intl.DateTimeFormat options
 * @returns Formatted date string in browser's local time
 */
export function formatLocalDate(
  utcDate: Date | string | undefined | null,
  options: Intl.DateTimeFormatOptions = {
    day: '2-digit',
    month: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  }
): string {
  if (!utcDate) return '—';
  const date = typeof utcDate === 'string' ? new Date(utcDate) : utcDate;

  // No timeZone specified = uses browser's local timezone
  return new Intl.DateTimeFormat(DEFAULT_LOCALE, options).format(date);
}

/**
 * Format a UTC date for display in browser's local timezone (compact format).
 * Shows day/month and time without year.
 *
 * @param utcDate - Date in UTC
 * @returns Formatted string like "15/01, 14:30"
 */
export function formatLocalDateCompact(utcDate: Date | string | undefined | null): string {
  if (!utcDate) return '—';
  const date = typeof utcDate === 'string' ? new Date(utcDate) : utcDate;

  return new Intl.DateTimeFormat(DEFAULT_LOCALE, {
    day: '2-digit',
    month: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  }).format(date);
}

/**
 * Format a UTC date as date only in browser's local timezone.
 * Shows day/month/year without time.
 *
 * @param utcDate - Date in UTC
 * @returns Formatted string like "15/01/2025"
 */
export function formatLocalDateOnly(utcDate: Date | string | undefined | null): string {
  if (!utcDate) return '—';
  const date = typeof utcDate === 'string' ? new Date(utcDate) : utcDate;

  return new Intl.DateTimeFormat(DEFAULT_LOCALE, {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
  }).format(date);
}

/**
 * Format a UTC date as long date in browser's local timezone.
 * Shows full month name and year.
 *
 * @param utcDate - Date in UTC
 * @returns Formatted string like "January 15, 2025"
 */
export function formatLocalDateLong(utcDate: Date | string | undefined | null): string {
  if (!utcDate) return '—';
  const date = typeof utcDate === 'string' ? new Date(utcDate) : utcDate;

  return new Intl.DateTimeFormat(DEFAULT_LOCALE, {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  }).format(date);
}

/**
 * Format a UTC date as long date with time in browser's local timezone.
 *
 * @param utcDate - Date in UTC
 * @returns Formatted string like "January 15, 2025, 14:30"
 */
export function formatLocalDateTimeLong(utcDate: Date | string | undefined | null): string {
  if (!utcDate) return '—';
  const date = typeof utcDate === 'string' ? new Date(utcDate) : utcDate;

  return new Intl.DateTimeFormat(DEFAULT_LOCALE, {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  }).format(date);
}
