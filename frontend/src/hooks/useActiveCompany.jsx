import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "../services/api";

const CompanyContext = createContext(null);

export function CompanyProvider({ children }) {
  const [companies, setCompanies] = useState([]);
  const [activeCompanyId, setActiveCompanyId] = useState(() => {
    const saved = localStorage.getItem("signal_stack_active_company");
    return saved ? Number(saved) : null;
  });
  const [systemStatus, setSystemStatus] = useState(null);
  const [loadingCompanies, setLoadingCompanies] = useState(true);
  const [globalSearch, setGlobalSearch] = useState("");

  const refreshCompanies = useCallback(async (preferredId = null) => {
    setLoadingCompanies(true);
    try {
      const [list, sys] = await Promise.all([api.listCompanies(), api.getSystemStatus()]);
      setCompanies(list);
      setSystemStatus(sys);
      if (preferredId) {
        setActiveCompanyId(preferredId);
        localStorage.setItem("signal_stack_active_company", String(preferredId));
      } else if (list.length > 0) {
        setActiveCompanyId((prev) => {
          const valid = prev && list.some((c) => c.id === prev);
          const next = valid ? prev : list[0].id;
          localStorage.setItem("signal_stack_active_company", String(next));
          return next;
        });
      } else {
        setActiveCompanyId(null);
        localStorage.removeItem("signal_stack_active_company");
      }
    } catch {
      // handled cleanly by individual pages
    } finally {
      setLoadingCompanies(false);
    }
  }, []);

  useEffect(() => {
    refreshCompanies();
  }, [refreshCompanies]);

  const selectCompany = useCallback((id) => {
    setActiveCompanyId(Number(id));
    localStorage.setItem("signal_stack_active_company", String(id));
  }, []);

  const activeCompany = companies.find((c) => c.id === activeCompanyId) || null;

  return (
    <CompanyContext.Provider
      value={{
        companies,
        activeCompany,
        activeCompanyId,
        selectCompany,
        refreshCompanies,
        systemStatus,
        loadingCompanies,
        globalSearch,
        setGlobalSearch,
      }}
    >
      {children}
    </CompanyContext.Provider>
  );
}

export function useActiveCompany() {
  const ctx = useContext(CompanyContext);
  if (!ctx) throw new Error("useActiveCompany must be used inside CompanyProvider");
  return ctx;
}
