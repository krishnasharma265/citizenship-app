import { MountainSnow, X } from "lucide-react";
import { useEffect, useRef, type ReactNode } from "react";
export function Brand() {
  return (
    <div className="brand">
      <MountainSnow size={32} aria-hidden />
      CitizenPath
    </div>
  );
}
export function Notice({
  children,
  retry,
}: {
  children: ReactNode;
  retry?: () => void;
}) {
  return (
    <div className="notice" role="alert">
      {children}
      {retry && (
        <button type="button" onClick={retry}>
          Retry
        </button>
      )}
    </div>
  );
}
export function Confirm({
  close,
  confirm,
  title = "Sign out?",
  detail = "Your staff session on this browser will end.",
  action = "Sign out",
}: {
  close: () => void;
  confirm: () => void;
  title?: string;
  detail?: string;
  action?: string;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const node = ref.current!;
    node.showModal();
    return () => node.close();
  }, []);
  return (
    <dialog ref={ref} aria-labelledby="confirm" onCancel={close}>
      <div className="flex justify-between items-center">
        <h2 id="confirm">{title}</h2>
        <button type="button" aria-label="Close" onClick={close}>
          <X />
        </button>
      </div>
      <p>{detail}</p>
      <div className="flex gap-3 justify-end mt-6">
        <button type="button" onClick={close}>
          Cancel
        </button>
        <button type="button" className="primary" onClick={confirm}>
          {action}
        </button>
      </div>
    </dialog>
  );
}
