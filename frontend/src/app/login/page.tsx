"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { GraduationCap, ShieldCheck } from "lucide-react";

const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";
const tokenKey = "smartcampus_access_token";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      const response = await fetch(`${apiUrl}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      const result: unknown = await response.json();
      if (!response.ok) {
        const detail = typeof result === "object" && result !== null && "detail" in result
          ? result.detail
          : "Connexion refusée.";
        throw new Error(typeof detail === "string" ? detail : "Vérifiez votre adresse et votre mot de passe.");
      }
      if (typeof result !== "object" || result === null || !("access_token" in result) || typeof result.access_token !== "string") {
        throw new Error("Le serveur n’a pas fourni de jeton de connexion valide.");
      }
      window.sessionStorage.setItem(tokenKey, result.access_token);
      router.replace("/admin/formations");
    } catch (loginError) {
      setError(loginError instanceof Error ? loginError.message : "Impossible de joindre le serveur.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="login-shell">
      <section className="login-visual">
        <Link className="brand" href="/" aria-label="SmartCampus accueil">
          <span className="brand-mark"><GraduationCap size={22} /></span>
          <span>SmartCampus <b>AI</b></span>
        </Link>
        <div className="login-copy">
          <div className="eyebrow-inline">Espace institutionnel</div>
          <h1>Gérez votre campus, simplement.</h1>
          <p>Accédez aux outils adaptés à votre profil : pilotage administratif, gestion pédagogique ou accompagnement des étudiants.</p>
        </div>
        <div className="login-trust"><ShieldCheck size={16} /> Connexion sécurisée pour le personnel autorisé</div>
      </section>
      <section className="login-form-wrap">
        <form className="login-form" onSubmit={submit}>
          <div className="eyebrow-inline">Bienvenue</div>
          <h1>Connectez-vous</h1>
          <p>Connexion réservée aux comptes Responsable enregistrés dans SmartCampus.</p>
          <div className="field"><label htmlFor="email">Adresse électronique</label><input id="email" type="email" autoComplete="username" required placeholder="nom@smartcampus.tn" value={email} onChange={(event) => setEmail(event.target.value)} /></div>
          <div className="field"><label htmlFor="password">Mot de passe</label><input id="password" type="password" autoComplete="current-password" required placeholder="Votre mot de passe" value={password} onChange={(event) => setPassword(event.target.value)} /></div>
          {error && <p className="error" role="alert">{error}</p>}
          <button className="login-submit" type="submit" disabled={loading}>{loading ? "Connexion…" : "Se connecter"}</button>
          <Link className="login-back" href="/">← Retour à l&apos;assistant</Link>
        </form>
      </section>
    </main>
  );
}
