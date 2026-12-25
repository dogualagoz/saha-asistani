import { encode } from 'uqr'

/** Telefon kameralarının kodu bulması için çevresinde 4 karelik boşluk gerekir. */
const QUIET_ZONE = 4

/** Karekodu tek SVG yolu olarak verir. Bir kare bir birimdir. */
export function qrPath(text: string): { size: number; path: string } {
  // Q düzeyi: etiketin dörtte biri kirlense de okunur.
  const { data, size } = encode(text, { ecc: 'Q', border: QUIET_ZONE })
  const path = data
    .flatMap((row, y) => row.map((dark, x) => (dark ? `M${x} ${y}h1v1h-1z` : '')))
    .join('')
  return { size, path }
}

export const machineUrl = (origin: string, machineId: string) =>
  `${origin}/m/${encodeURIComponent(machineId)}`

/** Bu adresle basılan kod yalnızca basıldığı bilgisayarda açılır. */
export const isLocalOnly = (url: string) =>
  ['localhost', '127.0.0.1', '[::1]'].includes(new URL(url).hostname)
