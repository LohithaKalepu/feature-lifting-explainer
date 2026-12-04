import { memo } from 'react'
import katex from 'katex'
import 'katex/dist/katex.min.css'

export const MathText = memo(function MathText({ tex, display = false, accent = false }: {
  tex: string
  display?: boolean
  accent?: boolean
}) {
  const html = katex.renderToString(tex, { displayMode: display, throwOnError: true })
  return <span className={`math-text${display ? ' math-display' : ''}${accent ? ' equation-accent' : ''}`}
    dangerouslySetInnerHTML={{ __html: html }} />
})
