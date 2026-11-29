import { About } from "./features/about/About";
import { Chat } from "./features/chat/Chat";
import { Community } from "./features/community/Community";
import { AirNow } from "./features/dashboard/AirNow";
import { Windows } from "./features/dashboard/Windows";
import { Forecast } from "./features/forecast/Forecast";
import { Household } from "./features/household/Household";
import { Impact } from "./features/impact/Impact";
import { IndoorLab } from "./features/indoor/IndoorLab";
import { Setup } from "./features/onboarding/Setup";
import { Routine } from "./features/routine/Routine";
import { Mast } from "./features/shell/Mast";
import { Rail } from "./features/shell/Rail";
import { listedWindows } from "./model/view";
import { useBriefing } from "./state/useBriefing";

export function App() {
  const session = useBriefing();
  const { t, air, plan } = session;
  const pmNow = plan?.facts.pm25_now ?? air?.series_pm25[0];

  return (
    <div className="app">
      <a className="skip" href="#main">{t("skip")}</a>
      <Mast
        t={t}
        placeLabel={session.place.label}
        language={session.language}
        theme={session.theme}
        onLanguage={session.setLanguage}
        onTheme={session.setTheme}
      />
      <div className="frame">
        <Rail t={t} />
        <main id="main" className="page">
          <p className="sr-only" aria-live="polite">{session.status}</p>
          {session.error ? (
            <p className="error" role="alert">
              {session.error} <button type="button" onClick={() => void session.loadAir()}>{t("retry")}</button>
            </p>
          ) : null}
          <Setup
            t={t}
            query={session.query}
            places={session.places}
            profile={session.profile}
            onQuery={session.search}
            onQuick={session.quickStart}
            onBuild={() => void session.loadPlan()}
            onPick={session.pickPlace}
            onPatch={session.patch}
          />
          <AirNow t={t} placeLabel={session.place.label} air={air} pmNow={pmNow} />
          <Windows t={t} items={listedWindows(air)} />
          {air ? <Forecast t={t} air={air} /> : null}
          {plan ? (
            <div className="split">
              <Routine t={t} plan={plan} />
              <Household t={t} plan={plan} />
            </div>
          ) : null}
          {plan ? <Impact t={t} plan={plan} /> : null}
          {air ? (
            <div className="split">
              <IndoorLab t={t} cadr={session.cadr} indoor={session.indoor} onSlide={session.slideCadr} />
              <Community t={t} brief={session.brief} onGenerate={session.generateBrief} />
            </div>
          ) : null}
          <Chat t={t} lines={session.chat} draft={session.draft} onDraft={session.setDraft} onSend={session.sendChat} />
          <About t={t} disclaimer={plan?.meta.disclaimer} />
        </main>
      </div>
      <footer><p>{t("footer")}</p></footer>
    </div>
  );
}
