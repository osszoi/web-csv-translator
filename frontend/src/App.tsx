import { useState } from 'react'
import { ColumnSelector } from './components/ColumnSelector.tsx'
import { DoneStep } from './components/DoneStep.tsx'
import { DropZone } from './components/DropZone.tsx'
import { EmailStep } from './components/EmailStep.tsx'
import { LanguageStep } from './components/LanguageStep.tsx'

type Step = 'drop' | 'language' | 'columns' | 'email' | 'done'

const App = () => {
  const [step, setStep] = useState<Step>('drop')
  const [file, setFile] = useState<File | null>(null)
  const [headers, setHeaders] = useState<string[]>([])
  const [sourceLang, setSourceLang] = useState('de')
  const [targetLang, setTargetLang] = useState('it')
  const [selectedColumns, setSelectedColumns] = useState<string[]>([])
  const [email, setEmail] = useState('')

  const handleFile = (f: File, h: string[]) => {
    setFile(f)
    setHeaders(h)
    setStep('language')
  }

  const handleLanguageConfirm = (source: string, target: string) => {
    setSourceLang(source)
    setTargetLang(target)
    setStep('columns')
  }

  const handleColumnsConfirm = (cols: string[]) => {
    setSelectedColumns(cols)
    setStep('email')
  }

  const handleEmailConfirm = async (em: string) => {
    const formData = new FormData()
    formData.append('file', file!)
    formData.append('email', em)
    formData.append('source_lang', sourceLang)
    formData.append('target_lang', targetLang)
    formData.append('columns', JSON.stringify(selectedColumns))

    const res = await fetch('/api/translate', { method: 'POST', body: formData })
    if (!res.ok) throw new Error('Upload failed')

    setEmail(em)
    setStep('done')
  }

  const reset = () => {
    setStep('drop')
    setFile(null)
    setHeaders([])
    setSelectedColumns([])
    setEmail('')
  }

  return (
    <>
      {step === 'drop' && <DropZone onFile={handleFile} />}

      {step === 'language' && file && (
        <LanguageStep
          file={file}
          sourceLang={sourceLang}
          targetLang={targetLang}
          onBack={() => setStep('drop')}
          onConfirm={handleLanguageConfirm}
        />
      )}

      {step === 'columns' && file && (
        <ColumnSelector
          file={file}
          headers={headers}
          onBack={() => setStep('language')}
          onConfirm={handleColumnsConfirm}
        />
      )}

      {step === 'email' && file && (
        <EmailStep
          file={file}
          onBack={() => setStep('columns')}
          onConfirm={handleEmailConfirm}
        />
      )}

      {step === 'done' && <DoneStep email={email} onReset={reset} />}
    </>
  )
}

export default App
