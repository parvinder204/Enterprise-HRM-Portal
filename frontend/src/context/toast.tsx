import { createContext, ReactNode, useContext, useState } from "react";

const Toast = createContext<(message: string, failed?: boolean) => void>(() => {});
export const useToast = () => useContext(Toast);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toast, setToast] = useState<{ id: number; message: string; failed?: boolean }>();
  const show = (message: string, failed?: boolean) => {
    const id = Date.now();
    setToast({ id, message, failed });
    setTimeout(() => setToast((t) => (t?.id === id ? undefined : t)), 4000);
  };
  return (
    <Toast.Provider value={show}>
      {children}
      <div role="status" className="fixed bottom-4 right-4 z-30 max-w-xs">
        {toast && <p className={`panel shadow-lg ${toast.failed ? "text-danger" : ""}`}>{toast.message}</p>}
      </div>
    </Toast.Provider>
  );
}
