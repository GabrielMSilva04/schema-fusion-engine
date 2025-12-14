import { AlertCircle } from 'lucide-react'

type NotImplementedProps = {
  feature: string
}

export function NotImplemented({ feature }: NotImplementedProps) {
  return (
    <div className="flex min-h-[400px] items-center justify-center">
      <div className="max-w-md rounded-lg border border-yellow-600/50 bg-yellow-900/10 p-8 text-center">
        <AlertCircle className="mx-auto mb-4 h-12 w-12 text-yellow-500" />
        <h2 className="mb-2 text-xl font-semibold text-foreground">
          {feature} - Coming Soon
        </h2>
        <p className="text-sm text-muted-foreground">
          This feature is currently under development. Check back later for
          updates.
        </p>
      </div>
    </div>
  )
}
