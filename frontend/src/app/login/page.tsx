"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent } from "react";
import { GraduationCap, ShieldCheck } from "lucide-react";

export default function LoginPage() {
  const router = useRouter();

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    router.replace("/admin");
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
          <p>Accès administrateur de démonstration. La connexion n&apos;est pas encore vérifiée par le backend.</p>
          <div className="field"><label htmlFor="email">Adresse électronique</label><input id="email" type="email" placeholder="nom@smartcampus.tn" defaultValue="admin@smartcampus.tn" /></div>
          <div className="field"><label htmlFor="password">Mot de passe</label><input id="password" type="password" placeholder="Votre mot de passe" defaultValue="demo" /></div>
          <div className="login-options"><label><input type="checkbox" defaultChecked /> Se souvenir de moi</label><a href="#">Mot de passe oublié ?</a></div>
          <button className="login-submit" type="submit">Se connecter</button>
          <Link className="login-back" href="/">← Retour à l&apos;assistant</Link>
        </form>
      </section>
    </main>
  );
}
