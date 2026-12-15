/**
 * Locale-independent numeric dates (dd.mm.yyyy, hh:mm), the common format in Uzbekistan for both languages.
 * Browsers often lack Uzbek month names in Intl data, so names are avoided on purpose.
 */
export function useFormat() {
  const formatter = new Intl.DateTimeFormat('ru-RU', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
  function date(value: string | null | undefined): string {
    return value ? formatter.format(new Date(value)) : ''
  }
  return { date }
}
