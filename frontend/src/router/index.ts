import { createRouter, createWebHistory } from 'vue-router'
import { savedPassword } from '@/access'
import { EXAM_PAGES, type Exam } from '@/config/exams'
import { PRODUCT_NAME } from '@/config/product'
import { accountExamId, lastExam, rememberExam } from '@/lastExam'
import { blockedClicks } from '@/landing2/survey'
import { BASIC_MAP, E8_MAP, EXTENDED_MAP } from '@/maps'
import { profile, profileExamId, refreshProfile } from '@/profile'
import { BASIC_DEMO_PROGRESS } from '@/maps/basic/demoProgress'
import { EXTENDED_DEMO_PROGRESS } from '@/maps/extended/demoProgress'
import { E8_DEMO_PROGRESS } from '@/maps/e8/demoProgress'

declare module 'vue-router' {
  interface RouteMeta {
    title?: string
    panel?: boolean
    exam?: Exam['id']
    /** Strona dostępna bez logowania. */
    public?: boolean
    /** Gość też może wejść, ale strona musi wiedzieć, czy ktoś jest zalogowany. */
    guest?: boolean
    /** Strona z ankiety wizytówek. */
    survey?: boolean
  }
}

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'home',
      component: () => import('@/views/landing3/PageA35.vue'),
    },
    {
      path: '/korepetytor',
      name: 'tutor',
      component: () => import('@/views/TutorView.vue'),
      meta: { title: 'Moi uczniowie' },
    },
    {
      path: '/korepetytor/arkusze',
      name: 'tutor-sheets',
      component: () => import('@/views/TutorSheetsView.vue'),
      meta: { title: 'Moje arkusze' },
    },
    {
      path: '/korepetytor/:id(\\d+)',
      name: 'tutor-student',
      component: () => import('@/views/TutorStudentView.vue'),
      props: true,
      meta: { title: 'Uczeń' },
    },
    {
      path: '/zajezdnia',
      name: 'depot',
      component: () => import('@/views/DepotView.vue'),
      meta: { title: 'Zajezdnia', panel: true },
    },
    {
      path: '/archiwum',
      name: 'archive',
      component: () => import('@/views/ArchiveView.vue'),
      meta: { title: 'Archiwum', panel: true },
    },
    {
      path: '/panel/haslo',
      name: 'panel-access',
      component: () => import('@/views/AccessView.vue'),
      meta: { title: 'Panel', public: true },
    },
    {
      path: '/logowanie',
      name: 'login',
      component: () => import('@/views/LoginView.vue'),
      props: { mode: 'login' },
      meta: { title: 'Logowanie', public: true },
    },
    {
      path: '/rejestracja',
      name: 'register',
      component: () => import('@/views/LoginView.vue'),
      props: { mode: 'register' },
      meta: { title: 'Rejestracja', public: true },
    },
    {
      path: '/konto',
      component: () => import('@/views/AccountView.vue'),
      children: [
        {
          path: '',
          name: 'account',
          component: () => import('@/views/account/ProfileTab.vue'),
          meta: { title: 'Profil' },
        },
        {
          path: 'postep/:exam(matura-podstawowa|matura-rozszerzona|e8)',
          name: 'account-progress',
          component: () => import('@/views/account/ProgressTab.vue'),
          props: true,
          meta: { title: 'Postęp' },
        },
        {
          path: 'platnosci',
          name: 'account-payments',
          component: () => import('@/views/account/PaymentsTab.vue'),
          meta: { title: 'Bilety' },
        },
        {
          path: 'ustawienia',
          name: 'account-settings',
          component: () => import('@/views/account/SettingsTab.vue'),
          meta: { title: 'Ustawienia' },
        },
      ],
    },
    {
      path: '/konto2/:variant(1|2|3|4|5)?',
      name: 'account-drafts',
      component: () => import('@/views/account2/Account2View.vue'),
      props: (route) => ({ variant: route.params.variant || '1' }),
      meta: { title: 'Wersje konta', panel: true },
    },
    {
      path: '/demo/postep/:exam(matura-podstawowa|matura-rozszerzona)',
      name: 'demo-progress',
      component: () => import('@/views/DemoProgressView.vue'),
      props: true,
      meta: { title: 'Przykładowy postęp', public: true },
    },
    {
      path: '/demo/zadanie',
      name: 'demo-task',
      component: () => import('@/views/DemoTaskView.vue'),
      meta: { title: 'Przykładowe zadanie', public: true },
    },
    {
      path: '/analiza/:exam(matura-podstawowa|matura-rozszerzona|e8)',
      name: 'analysis',
      component: () => import('@/views/AnalysisView.vue'),
      props: true,
      meta: { title: 'Analiza arkuszy', guest: true },
    },
    {
      path: '/potwierdz-adres',
      name: 'confirm-email',
      component: () => import('@/views/ConfirmEmailView.vue'),
      meta: { title: 'Potwierdzenie adresu', public: true },
    },
    {
      path: '/tydzien/potwierdz',
      name: 'weekly-confirm',
      component: () => import('@/views/WeeklyConfirmView.vue'),
      meta: { title: 'Potwierdzenie adresu', public: true },
    },
    {
      // Podsumowanie tygodnia z maila; otwiera je klucz z linku, bez logowania.
      path: '/tydzien/:reportKey',
      name: 'weekly-report',
      component: () => import('@/views/WeeklyReportView.vue'),
      props: true,
      meta: { title: 'Tydzień z matematyką', public: true },
    },
    {
      path: '/nie-pamietam-hasla',
      name: 'password-link',
      component: () => import('@/views/PasswordLinkView.vue'),
      meta: { title: 'Ustaw hasło', public: true },
    },
    {
      path: '/nowe-haslo',
      name: 'new-password',
      component: () => import('@/views/NewPasswordView.vue'),
      meta: { title: 'Nowe hasło', public: true },
    },
    {
      path: '/regulamin',
      name: 'terms',
      component: () => import('@/views/TermsView.vue'),
      meta: { title: 'Regulamin', public: true },
    },
    {
      path: '/polityka-prywatnosci',
      name: 'privacy',
      component: () => import('@/views/PrivacyView.vue'),
      meta: { title: 'Polityka prywatności', public: true },
    },
    {
      // Ta sama wizytówka co pod /, ale bez przenoszenia zalogowanego na jego mapę.
      path: '/wizytowka',
      name: 'landing',
      component: () => import('@/views/landing3/PageA35.vue'),
      meta: { public: true },
    },
    {
      path: '/ankieta',
      name: 'survey',
      component: () => import('@/views/landing2/SurveyList.vue'),
      meta: { title: 'Ankieta', public: true },
    },
    {
      path: '/wizytowka/:page(a|b|c|d|e|f|g)',
      name: 'survey-page',
      component: () => import('@/views/landing2/SurveyPage.vue'),
      props: true,
      meta: { public: true, survey: true },
    },
    {
      path: '/wizytowka3/:tab(mapa|bilet)?',
      name: 'variants-3',
      component: () => import('@/views/landing3/VariantsIndex.vue'),
      props: (route) => ({ tab: route.params.tab || 'strony' }),
      meta: { title: 'Wizytówka 3.0', panel: true },
    },
    {
      path: '/wizytowka3/a',
      component: () => import('@/views/landing3/PageA.vue'),
      meta: { title: 'Stacje w kolorze 3.0', panel: true },
    },
    {
      path: '/wizytowka3/a35',
      component: () => import('@/views/landing3/PageA35.vue'),
      meta: { title: 'Stacje w kolorze 3.5', panel: true },
    },
    {
      // Dawne adresy dwóch wariantów kasownika, zanim wybrany został ten z przyciskami.
      path: '/wizytowka3/a35/:printer(przyciski|dotyk)',
      redirect: '/wizytowka3/a35',
    },
    {
      path: '/wizytowka3/b',
      component: () => import('@/views/landing3/PageB.vue'),
      meta: { title: 'Tablica odjazdów 3.0', panel: true },
    },
    {
      path: '/wizytowka3/zeszyt',
      component: () => import('@/views/landing3/PageNotebook.vue'),
      meta: { title: 'Zeszyt w kratkę', panel: true },
    },
    {
      path: '/wizytowka3/telefon',
      component: () => import('@/views/landing3/PagePhone.vue'),
      meta: { title: 'Aplikacja w telefonie', panel: true },
    },
    {
      path: '/wizytowka3/:look(a|b)/:screen(logowanie|mapa|zadanie)',
      component: () => import('@/views/landing3/AppScreen.vue'),
      props: true,
      meta: { title: 'Ekran aplikacji', public: true },
    },
    {
      path: '/wizytowka3/mapa/:variant(1|2|3|4|5)',
      component: () => import('@/views/landing3/MapLab.vue'),
      props: true,
      meta: { title: 'Mapa tematów: wariant', panel: true },
    },
    {
      path: '/wizytowka3/bilet/:variant(1|2|3|4|5|6)',
      component: () => import('@/views/landing3/TicketLab.vue'),
      props: true,
      meta: { title: 'Bilet: wariant', panel: true },
    },
    {
      path: '/style',
      name: 'styles',
      component: () => import('@/views/styles/StylesIndex.vue'),
      meta: { title: 'Style stron', panel: true },
    },
    {
      path: '/style/tablica/logowanie',
      name: 'style-board-login',
      component: () => import('@/views/styles/BoardLogin.vue'),
      meta: { title: 'Tablica: logowanie', panel: true },
    },
    {
      path: '/style/tablica/mapa',
      name: 'style-board-map',
      component: () => import('@/views/styles/BoardMap.vue'),
      meta: { title: 'Tablica: mapa', panel: true },
    },
    {
      path: '/style/tablica/zadanie',
      name: 'style-board-task',
      component: () => import('@/views/styles/BoardTask.vue'),
      meta: { title: 'Tablica: zadanie', panel: true },
    },
    {
      path: '/panel',
      name: 'panel',
      component: () => import('@/views/PanelView.vue'),
      meta: { title: 'Panel', panel: true },
    },
    {
      path: '/panel/zadanie/:id',
      name: 'panel-task',
      component: () => import('@/views/PanelTaskView.vue'),
      meta: { title: 'Zadanie', panel: true },
    },
    {
      path: '/panel/warianty',
      name: 'panel-templates',
      component: () => import('@/views/PanelTemplatesView.vue'),
      meta: { title: 'Warianty', panel: true },
    },
    {
      path: '/panel/warianty/:id',
      name: 'panel-template',
      component: () => import('@/views/PanelTemplateView.vue'),
      meta: { title: 'Szablon wariantów', panel: true },
    },
    {
      path: '/panel/oceny-ai',
      name: 'panel-ai-grades',
      component: () => import('@/views/PanelAiGradesView.vue'),
      meta: { title: 'Oceny AI', panel: true },
    },
    {
      path: '/panel/oceny-trudnosci',
      name: 'panel-ratings',
      component: () => import('@/views/PanelRatingsView.vue'),
      meta: { title: 'Oceny trudności', panel: true },
    },
    {
      path: '/panel/arkusze',
      name: 'panel-sheets',
      component: () => import('@/views/PanelSheetsView.vue'),
      meta: { title: 'Arkusze', panel: true },
    },
    {
      path: '/panel/arkusze/postep',
      name: 'panel-progress',
      component: () => import('@/views/PanelProgressView.vue'),
      meta: { title: 'Postęp uczniów', panel: true },
    },
    {
      path: '/panel/arkusze/sklad',
      name: 'panel-sheet-compositions',
      component: () => import('@/views/PanelSheetCompositionsView.vue'),
      meta: { title: 'Składanie arkuszy', panel: true },
    },
    {
      path: '/panel/arkusze/sklad/:previewId(\\d+)/:exam(matura-podstawowa|matura-rozszerzona|e8)/:edition(dom|lekcja)',
      name: 'panel-composition-preview',
      component: () => import('@/views/SheetPrintView.vue'),
      props: (route) => ({ ...route.params, sheetKey: '' }),
      meta: { title: 'Podgląd arkusza', panel: true },
    },
    {
      path: '/panel/arkusze/:id(\\d+)',
      name: 'panel-sheet',
      component: () => import('@/views/PanelSheetView.vue'),
      props: true,
      meta: { title: 'Wynik arkusza', panel: true },
    },
    {
      path: '/panel/konta',
      name: 'panel-accounts',
      component: () => import('@/views/PanelAccountsView.vue'),
      meta: { title: 'Konta', panel: true },
    },
    {
      path: '/panel/aktywnosc',
      name: 'panel-activity',
      component: () => import('@/views/PanelActivityView.vue'),
      meta: { title: 'Aktywność', panel: true },
    },
    {
      path: '/panel/uczniowie',
      name: 'panel-students',
      component: () => import('@/views/PanelStudentsView.vue'),
      meta: { title: 'Uczniowie', panel: true },
    },
    {
      path: '/panel/role',
      name: 'panel-roles',
      component: () => import('@/views/PanelRolesView.vue'),
      meta: { title: 'Role', panel: true },
    },
    {
      path: '/panel/ankieta',
      name: 'panel-survey',
      component: () => import('@/views/PanelSurveyView.vue'),
      meta: { title: 'Ankieta', panel: true },
    },
    {
      path: '/platnosc',
      name: 'payment',
      component: () => import('@/views/PaymentView.vue'),
      meta: { title: 'Bilety', public: true },
    },
    {
      path: '/wkrotce',
      name: 'coming-soon',
      component: () => import('@/views/ComingSoonView.vue'),
      meta: { title: 'Wkrótce', public: true },
    },
    {
      path: '/matura-podstawowa',
      name: 'basic-matura',
      component: () => import('@/views/ExamView.vue'),
      props: { map: BASIC_MAP, progress: BASIC_DEMO_PROGRESS },
      meta: { title: 'Matura podstawowa', exam: 'matura-podstawowa' },
    },
    {
      path: '/matura-rozszerzona',
      name: 'extended-matura',
      component: () => import('@/views/ExamView.vue'),
      props: { map: EXTENDED_MAP, progress: EXTENDED_DEMO_PROGRESS },
      meta: { title: 'Matura rozszerzona', exam: 'matura-rozszerzona' },
    },
    {
      path: '/e8',
      name: 'e8-exam',
      component: () => import('@/views/ExamView.vue'),
      props: { map: E8_MAP, progress: E8_DEMO_PROGRESS },
      meta: { title: 'Egzamin ósmoklasisty', exam: 'e8' },
    },
    {
      path: '/:exam(matura-podstawowa|matura-rozszerzona|e8)/cwicz/:topic',
      name: 'practice-topic',
      component: () => import('@/views/PracticeView.vue'),
      props: (route) => ({ ...route.params, mode: 'cwiczenie' }),
      meta: { title: 'Ćwiczenie' },
    },
    {
      path: '/:exam(matura-podstawowa|matura-rozszerzona|e8)/cwicz/:topic/:taskId(\\d+)',
      name: 'practice-task',
      component: () => import('@/views/PracticeView.vue'),
      props: (route) => ({ ...route.params, mode: 'cwiczenie' }),
      meta: { title: 'Ćwiczenie' },
    },
    {
      path: '/:exam(matura-podstawowa|matura-rozszerzona|e8)/zadania/:topic',
      name: 'topic-tasks',
      component: () => import('@/views/TopicTasksView.vue'),
      props: true,
      meta: { title: 'Lista zadań' },
    },
    {
      path: '/e8/dzialania-pisemne',
      name: 'written-calculation',
      component: () => import('@/views/WrittenCalculationView.vue'),
      meta: { title: 'Działania pisemne', exam: 'e8' },
    },
    {
      path: '/e8/tabliczka-mnozenia',
      name: 'times-table',
      component: () => import('@/views/TimesTableView.vue'),
      meta: { title: 'Tabliczka mnożenia', exam: 'e8' },
    },
    {
      path: '/:exam(matura-podstawowa|matura-rozszerzona|e8)/teoria',
      name: 'notes',
      component: () => import('@/views/NotesView.vue'),
      props: true,
      meta: { title: 'Notatki', guest: true },
    },
    {
      path: '/:exam(matura-podstawowa|matura-rozszerzona|e8)/teoria/:topic',
      name: 'theory',
      component: () => import('@/views/TheoryView.vue'),
      props: true,
      meta: { title: 'Teoria' },
    },
    {
      path: '/:exam(matura-podstawowa|matura-rozszerzona|e8)/teoria/:topic/:note',
      name: 'theory-note',
      component: () => import('@/views/TheoryView.vue'),
      props: true,
      meta: { title: 'Teoria', guest: true },
    },
    {
      path: '/:exam(matura-podstawowa|matura-rozszerzona|e8)/arkusz-diagnostyczny',
      name: 'diagnostic',
      component: () => import('@/views/DiagnosticView.vue'),
      props: true,
      meta: { title: 'Arkusz diagnostyczny', public: true },
    },
    {
      path: '/:exam(matura-podstawowa|matura-rozszerzona|e8)/praca-domowa',
      name: 'homework',
      component: () => import('@/views/HomeworkView.vue'),
      props: true,
      meta: { title: 'Praca domowa' },
    },
    {
      path: '/:exam(matura-podstawowa|matura-rozszerzona|e8)/powtorki',
      name: 'reviews',
      component: () => import('@/views/PracticeView.vue'),
      props: (route) => ({ ...route.params, mode: 'powtorka' }),
      meta: { title: 'Powtórki' },
    },
    {
      path: '/:exam(matura-podstawowa|matura-rozszerzona|e8)/losowe',
      name: 'random-task',
      component: () => import('@/views/PracticeView.vue'),
      props: (route) => ({ ...route.params, mode: 'losowe' }),
      meta: { title: 'Losowe zadanie' },
    },
    {
      path: '/:exam(matura-podstawowa|matura-rozszerzona|e8)/arkusze',
      name: 'sheets',
      component: () => import('@/views/SheetListView.vue'),
      props: true,
      meta: { title: 'Arkusze CKE' },
    },
    {
      path: '/:exam(matura-podstawowa|matura-rozszerzona|e8)/arkusze-sprawdzajace',
      name: 'check-sheets',
      component: () => import('@/views/SheetListView.vue'),
      props: (route) => ({ exam: route.params.exam, check: true }),
      meta: { title: 'Arkusze sprawdzające' },
    },
    {
      path: '/:exam(matura-podstawowa|matura-rozszerzona|e8)/arkusze-rozwiazane',
      name: 'solved-sheets',
      component: () => import('@/views/SolvedSheetsView.vue'),
      props: true,
      meta: { title: 'Rozwiązane arkusze' },
    },
    {
      path: '/:exam(matura-podstawowa|matura-rozszerzona|e8)/arkusze-rozwiazane/statystyki',
      name: 'sheet-stats',
      component: () => import('@/views/SheetStatsView.vue'),
      props: true,
      meta: { title: 'Statystyki arkuszy' },
    },
    {
      path: '/:exam(matura-podstawowa|matura-rozszerzona|e8)/arkusz/wynik/:id(\\d+)',
      name: 'sheet-result',
      component: () => import('@/views/SheetResultView.vue'),
      props: true,
      meta: { title: 'Wynik arkusza' },
    },
    {
      path: '/:exam(matura-podstawowa|matura-rozszerzona|e8)/arkusz/wynik/:id(\\d+)/zadanie/:taskId(\\d+)',
      name: 'sheet-result-task',
      component: () => import('@/views/SheetTaskView.vue'),
      props: true,
      meta: { title: 'Zadanie z arkusza' },
    },
    {
      path: '/:exam(matura-podstawowa|matura-rozszerzona|e8)/arkusz/:sheetKey/druk',
      name: 'sheet-print',
      component: () => import('@/views/SheetPrintView.vue'),
      props: true,
      meta: { title: 'Wydruk arkusza' },
    },
    {
      path: '/:exam(matura-podstawowa|matura-rozszerzona|e8)/arkusz/:sheetKey',
      name: 'sheet',
      component: () => import('@/views/SheetView.vue'),
      props: true,
      meta: { title: 'Arkusz' },
    },
    {
      path: '/:pathMatch(.*)*',
      name: 'not-found',
      component: () => import('@/views/NotFoundView.vue'),
      meta: { title: 'Nie ma takiej strony', public: true },
    },
  ],
  scrollBehavior(to, _from, savedPosition) {
    if (savedPosition) return savedPosition
    if (to.hash) {
      // scrollIntoView uwzględnia scroll-margin, więc sekcja nie chowa się pod nagłówkiem.
      document.getElementById(decodeURIComponent(to.hash.slice(1)))?.scrollIntoView()
      return false
    }
    return { top: 0 }
  },
})

// Korepetytor podgląda zadania i własne arkusze bez swojego biletu.
const OPEN_FOR_TUTOR = ['practice-task', 'sheet-print']

// Z ankiety wizytówek wolno przejść tylko do tych stron. Przycisk do aplikacji zostawia
// oceniającego na miejscu, a dymek ankiety wyjaśnia dlaczego.
const OPEN_FROM_SURVEY = ['survey', 'survey-page', 'terms', 'privacy']

// Tu sprawdzamy tylko, czy ktoś jest zalogowany i czy zapamiętano hasło panelu. Czy wolno mu
// czytać dane, rozstrzyga backend przy każdym zapytaniu.
router.beforeEach(async (to, from) => {
  if (to.meta.panel) {
    if (savedPassword()) return
    return { name: 'panel-access', query: { dalej: to.fullPath } }
  }
  if (from.meta.survey && !profile.value && !OPEN_FROM_SURVEY.includes(String(to.name))) {
    blockedClicks.value++
    return false
  }
  // Kto na tym urządzeniu nie otworzył jeszcze mapy, widzi wizytówkę bez czekania na serwer.
  const start = to.name === 'home'
  if (to.meta.public || (start && !lastExam.value)) return
  try {
    if (!profile.value) await refreshProfile()
  } catch {
    // Strona sama pokaże, że serwer nie odpowiada.
    return
  }
  if (start) return profile.value ? EXAM_PAGES[accountExamId.value] : undefined
  if (!profile.value) {
    return to.meta.guest ? undefined : { name: 'login', query: { dalej: to.fullPath } }
  }
  const tutorPreview = profile.value.is_tutor && OPEN_FOR_TUTOR.includes(String(to.name))
  if ((to.meta.exam || to.params.exam) && !profile.value.exams.length && !tutorPreview) {
    return { name: 'payment' }
  }
  // Gość ogląda analizę każdego egzaminu, a uczeń tylko swoich.
  if (to.name === 'analysis' && !profile.value.exams.some((exam) => exam === to.params.exam)) {
    return { name: 'analysis', params: { exam: profileExamId.value } }
  }
})

const homeTitle = document.title || PRODUCT_NAME
const canonical = document.querySelector<HTMLLinkElement>('link[rel="canonical"]')
const publicPages = ['home', 'analysis', 'terms', 'privacy']

router.afterEach((to, _from, failure) => {
  // Zatrzymane przejście zostawia użytkownika na starej stronie, więc tytuł też zostaje.
  if (failure) return
  const title = to.meta.title ? `${to.meta.title} · ${PRODUCT_NAME}` : PRODUCT_NAME
  document.title = to.name === 'home' ? homeTitle : title
  if (canonical) {
    if (publicPages.includes(String(to.name))) {
      const url = new URL(canonical.href)
      url.pathname = to.path.toLowerCase().replace(/\/$/, '') || '/'
      canonical.href = url.href
      if (!canonical.isConnected) document.head.append(canonical)
    } else {
      canonical.remove()
    }
  }
  // Na stronie egzaminu ikona karty to kształt jego stacji z mapy, wszędzie indziej litera M.
  const icon = document.querySelector<HTMLLinkElement>('link[rel="icon"]')
  if (icon) icon.href = to.meta.exam ? `/favicon-${to.meta.exam}.svg` : '/favicon.svg'
  if (to.meta.exam) rememberExam(to.meta.exam)
})

export default router
