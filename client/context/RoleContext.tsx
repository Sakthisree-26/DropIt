import React, { createContext, useContext, useState, ReactNode } from 'react';

type Role = 'USER' | 'RECYCLER' | null;

interface RoleContextType {
  role: Role;
  setRole: (role: Role) => void;
  isLoggedIn: boolean;
  logout: () => void;
}

const RoleContext = createContext<RoleContextType>({
  role: null,
  setRole: () => {},
  isLoggedIn: false,
  logout: () => {},
});

export const RoleProvider = ({ children }: { children: ReactNode }) => {
  const [role, setRoleState] = useState<Role>(null);

  const setRole = (newRole: Role) => {
    setRoleState(newRole);
    console.log('🔑 Role set to:', newRole);
  };

  const logout = () => {
    setRoleState(null);
    console.log('👋 Logged out');
  };

  return (
    <RoleContext.Provider 
      value={{ 
        role, 
        setRole, 
        isLoggedIn: role !== null,
        logout 
      }}
    >
      {children}
    </RoleContext.Provider>
  );
};

export const useRole = () => useContext(RoleContext);
