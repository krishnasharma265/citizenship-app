// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'strings.dart';

// ignore_for_file: type=lint

/// The translations for English (`en`).
class StringsEn extends Strings {
  StringsEn([String locale = 'en']) : super(locale);

  @override
  String get brand => 'CitizenPath';

  @override
  String get home => 'Home';

  @override
  String get study => 'Study';

  @override
  String get test => 'Test';

  @override
  String get progress => 'Progress';

  @override
  String get profile => 'Profile';

  @override
  String get dark => 'Use dark theme';

  @override
  String get light => 'Use light theme';

  @override
  String get otherLanguage => 'Français';

  @override
  String get languageCode => 'FR';

  @override
  String get language => 'Switch to French';

  @override
  String get start => 'Getting ready';

  @override
  String get hero => 'Discover\nCanada';

  @override
  String get eyebrow => 'CITIZENSHIP PREP';

  @override
  String get explore => 'Explore';

  @override
  String get toolkit => 'Your toolkit';

  @override
  String get studyTitle => 'Study guide';

  @override
  String get studyHint => 'Explore chapters and topics';

  @override
  String get testTitle => 'Test preparation';

  @override
  String get testHint => 'Practice and timed mock tests';

  @override
  String get progressTitle => 'Learning progress';

  @override
  String get progressHint => 'Review activity and study goals';

  @override
  String get studyEmpty => 'No published material is available here yet.';

  @override
  String get progressEmpty =>
      'No activity in this period. Try another range or start studying.';

  @override
  String get profileHint => 'Manage your account and this device.';

  @override
  String get disclaimer =>
      'Independent study tool. Not affiliated with the Government of Canada.';

  @override
  String get development => 'Development';

  @override
  String get check => 'Check backend connection';

  @override
  String get checking => 'Checking connection';

  @override
  String get online => 'The backend is reachable.';

  @override
  String get offline =>
      'Could not reach the backend. Check the connection and try again.';

  @override
  String get retry => 'Try again';

  @override
  String get configError => 'This build needs a valid server configuration.';

  @override
  String get missing => 'This page is unavailable.';

  @override
  String get backHome => 'Return home';

  @override
  String get welcome => 'Welcome to CitizenPath';

  @override
  String get begin => 'Get started';

  @override
  String get onboard => 'Study in your language';

  @override
  String get intro =>
      'Prepare for Canadian citizenship at your own pace. Choose a language for the app and your registration email.';

  @override
  String get english => 'English';

  @override
  String get french => 'French';

  @override
  String get register => 'Create an account';

  @override
  String get login => 'Sign in';

  @override
  String get logout => 'Sign out';

  @override
  String get email => 'Email address';

  @override
  String get password => 'Password';

  @override
  String get newPassword => 'New password';

  @override
  String get showPassword => 'Show password';

  @override
  String get hidePassword => 'Hide password';

  @override
  String get badEmail => 'Enter a valid email address.';

  @override
  String get badPassword => 'Use 12 to 256 characters.';

  @override
  String get requiredPassword => 'Enter your password.';

  @override
  String get verify => 'Verify email';

  @override
  String get resend => 'Resend verification';

  @override
  String get resendHint =>
      'Enter the email and password you used to register. A new link replaces earlier links.';

  @override
  String get forgot => 'Forgot password?';

  @override
  String get recovery => 'Send a reset link';

  @override
  String get reset => 'Reset password';

  @override
  String get link => 'Email link or token';

  @override
  String get linkHint =>
      'Paste the latest link from your email or the token after #token=.';

  @override
  String get checkMail =>
      'If eligible, you’ll receive an email. Check your spam folder too.';

  @override
  String get verified => 'Email verified. Sign in to continue.';

  @override
  String get passwordChanged => 'Password updated. Sign in again.';

  @override
  String get badLink => 'This link is invalid or expired. Request a new one.';

  @override
  String get badLogin =>
      'Check your email and password and make sure your address is verified.';

  @override
  String get busyServer => 'Too many requests. Try again later.';

  @override
  String get serviceError =>
      'We couldn’t complete this request. Please try again.';

  @override
  String get invalidInput => 'Check your entries and try again.';

  @override
  String get storageError =>
      'Secure storage is unavailable. Unlock your device and try again.';

  @override
  String get expired => 'Your session ended. Sign in again.';

  @override
  String get localOnly =>
      'Signed out on this device. Server sign-out could not be confirmed.';

  @override
  String get forget => 'Clear this device’s session';

  @override
  String get guestStudy => 'Browse lessons as a guest';

  @override
  String get guestHint => 'Sign in to save your progress';

  @override
  String get chapters => 'Chapters';

  @override
  String get topics => 'Topics';

  @override
  String get lessons => 'Lessons';

  @override
  String get searchTitles => 'Search these titles';

  @override
  String get noResults => 'No matching titles. Try another search.';

  @override
  String get unavailableLesson =>
      'This version is no longer available. Return to the library for current lessons.';

  @override
  String get sources => 'Sources';

  @override
  String get finishLesson => 'Mark as complete';

  @override
  String get doneLesson => 'Completed';

  @override
  String get previousLesson => 'Previous lesson';

  @override
  String get nextLesson => 'Next lesson';

  @override
  String get library => 'Study library';

  @override
  String get returning => 'Welcome back';

  @override
  String get firstStudy => 'Ready to start?';

  @override
  String get continueStudy => 'Continue learning';

  @override
  String get recentStudy => 'Recent activity';

  @override
  String get streak => 'Current streak';

  @override
  String get reviewAreas => 'Areas to review';

  @override
  String get nothingWeak => 'No current areas flagged in this summary.';

  @override
  String get noActivity => 'Your activity will appear here as you study.';

  @override
  String get window => 'Last 90 days · UTC';

  @override
  String get practiceLink => 'Practice questions';

  @override
  String get mockLink => 'Mock exam';

  @override
  String get refreshData => 'Refresh';

  @override
  String lessonCount(Object done, Object total) {
    return '$done of $total lessons complete';
  }

  @override
  String dayCount(num days) {
    String _temp0 = intl.Intl.pluralLogic(
      days,
      locale: localeName,
      other: '$days days',
      one: '1 day',
      zero: '0 days',
    );
    return '$_temp0';
  }

  @override
  String eventCount(Object events, Object lessons) {
    return 'Activities: $events · Lessons: $lessons';
  }

  @override
  String get noLessons => 'No current lessons';

  @override
  String get progressUnavailable => 'Progress unavailable';

  @override
  String get unfinished => 'Unfinished';

  @override
  String get practiceHint => 'Review one question at a time';

  @override
  String get mockHint => 'Prepare for a timed session';

  @override
  String get guestPractice => 'Practise as a guest';

  @override
  String get practiceTitle => 'Practice';

  @override
  String get chooseScope => 'Choose what to practise';

  @override
  String get allScope => 'All chapters';

  @override
  String get chapterScope => 'By chapter';

  @override
  String get topicScope => 'By topic';

  @override
  String get difficulty => 'Difficulty';

  @override
  String get anyDifficulty => 'All levels';

  @override
  String get introductory => 'Introductory';

  @override
  String get intermediate => 'Intermediate';

  @override
  String get advanced => 'Advanced';

  @override
  String get howMany => 'Number of questions';

  @override
  String get rangeHint => 'Enter a number from 1 to 50.';

  @override
  String get startPractice => 'Start practice';

  @override
  String get guestPolicy =>
      'Guest practice lasts up to two hours. Keep this app open to continue. Results are not saved to an account.';

  @override
  String get practiceLanguage =>
      'Questions and feedback stay in the language you start with.';

  @override
  String get pastPractice => 'Practice history';

  @override
  String get noPractice => 'Your practice sessions will appear here.';

  @override
  String get resumePractice => 'Resume';

  @override
  String get earlierPractice => 'Older sessions';

  @override
  String get laterPractice => 'Newer sessions';

  @override
  String practicePosition(Object number, Object total) {
    return 'Question $number of $total';
  }

  @override
  String get chooseOne => 'Choose one answer';

  @override
  String get trueFalse => 'True or false';

  @override
  String get checkAnswer => 'Submit answer';

  @override
  String get right => 'Correct';

  @override
  String get wrong => 'Incorrect';

  @override
  String get answerLabel => 'Correct answer';

  @override
  String get chosenLabel => 'Your answer';

  @override
  String get why => 'Explanation';

  @override
  String get nextPrompt => 'Next question';

  @override
  String get summaryAction => 'View summary';

  @override
  String get finishedPractice => 'Practice complete';

  @override
  String resultLabel(Object count, Object right) {
    return '$right correct out of $count answered';
  }

  @override
  String answeredLabel(Object count, Object total) {
    return '$count of $total answered';
  }

  @override
  String get newPractice => 'New session';

  @override
  String get leavePractice => 'Leave this session';

  @override
  String get leaveGuest =>
      'Leaving discards this guest session. You can stay and finish it now.';

  @override
  String get leaveMember =>
      'You can resume from practice history. Any feedback still waiting for a retry may be lost.';

  @override
  String get keepGoing => 'Keep practising';

  @override
  String get noQuestions =>
      'There aren’t enough published questions for this selection. Try fewer questions or broader filters.';

  @override
  String get practiceGone =>
      'This session has expired or is unavailable. Start a new session.';

  @override
  String get questionGone =>
      'This question or one of its sources is no longer available. Start a new session.';

  @override
  String get turnChanged =>
      'The session changed. Check your history or start again.';

  @override
  String get retryAnswer => 'Retry the same answer';

  @override
  String get creationUnknown =>
      'The request may have reached the server. Starting again creates a separate session.';

  @override
  String get historyDetail => 'Session details';

  @override
  String get practiceDone => 'Completed';

  @override
  String get practiceOpen => 'In progress';

  @override
  String get partialResults =>
      'Some results are missing here. Check your practice history.';

  @override
  String get examIntro =>
      'Rehearse under a continuous timer. Your results are for study only.';

  @override
  String get examInstructions => 'Exam instructions';

  @override
  String get examHistory => 'Exam history';

  @override
  String get examEmpty => 'No mock exams yet.';

  @override
  String get examLanguage => 'Question language';

  @override
  String examDetails(Object count, Object duration) {
    return '$count questions · $duration (min:sec)';
  }

  @override
  String examTarget(Object threshold) {
    return 'Correct answers required: $threshold';
  }

  @override
  String get examRules =>
      'The timer keeps running if you leave or lose connection. Only answers saved by the server count. You may change them before submission. Unanswered questions count as incorrect.';

  @override
  String get examFlagsHint =>
      'Review flags stay on this device until the app closes.';

  @override
  String get examStart => 'Start timed exam';

  @override
  String get examResume => 'Resume exam';

  @override
  String get examUnavailable =>
      'The exam or its approved question set is unavailable. Try again later.';

  @override
  String get examReturn => 'Return to exam home';

  @override
  String get examExit => 'Leave exam. Time keeps running.';

  @override
  String examRemaining(Object time) {
    return 'Time remaining: $time';
  }

  @override
  String get examWarning => 'Time is running low';

  @override
  String get examExpired =>
      'Time is up. Answers are locked. Waiting for the server to confirm the result.';

  @override
  String get examSaving => 'Saving…';

  @override
  String get examSaved => 'Saved on server';

  @override
  String get examUnsynced =>
      'Save unconfirmed. Reconnect to check the server before continuing.';

  @override
  String get examChanged =>
      'Answers changed elsewhere. Review the latest server answers.';

  @override
  String get examNotSaved =>
      'Your change was not saved. The current server answer is shown.';

  @override
  String get examPick => 'Select an answer to save it.';

  @override
  String get examMark => 'Mark for review';

  @override
  String get examUnmark => 'Remove review flag';

  @override
  String get examPrevious => 'Previous question';

  @override
  String get examReview => 'Review answers';

  @override
  String get examAnswered => 'Answered';

  @override
  String get examBlank => 'Unanswered';

  @override
  String get examFlagged => 'Marked for review';

  @override
  String get examSubmit => 'Submit exam';

  @override
  String get examConfirm => 'Submit saved answers?';

  @override
  String get examFinal =>
      'This ends your exam. You cannot change your answers afterwards.';

  @override
  String get examCancel => 'Back to review';

  @override
  String get examUnavailableQuestion =>
      'A question is unavailable. Ask the server to check this attempt before continuing.';

  @override
  String get examSettle => 'Check attempt';

  @override
  String get examInvalid => 'Exam invalidated';

  @override
  String get examInvalidHint =>
      'The question set could not be verified. No score was recorded.';

  @override
  String get examResult => 'Exam result';

  @override
  String get examPass => 'Target reached';

  @override
  String get examFail => 'Below target';

  @override
  String get examTimeout => 'Finalized at the time limit';

  @override
  String get examManual => 'Submitted manually';

  @override
  String examTaken(Object duration) {
    return 'Time taken: $duration';
  }

  @override
  String get examNoReview => 'Detailed review is unavailable for this attempt.';

  @override
  String get examSync => 'Check saved answers';

  @override
  String get examWaiting =>
      'The request could not be confirmed. Check the server before trying again.';

  @override
  String get examChoice => 'Multiple choice';

  @override
  String get examAnswerKey => 'Expected answer';

  @override
  String get overviewTab => 'Overview';

  @override
  String get conceptTab => 'Concepts';

  @override
  String get weeklyTab => 'Weekly trends';

  @override
  String get dailyTab => 'Daily activity';

  @override
  String get missedTab => 'Missed questions';

  @override
  String get missedEmpty =>
      'No missed practice questions available in this period.';

  @override
  String get recallNote =>
      'Recall only. Your choice stays on this screen and is never graded. Practice uses a separate selection of questions.';

  @override
  String get dateFilter => 'Study period';

  @override
  String get rangeNote =>
      'Dates include both endpoints in UTC. Lesson progress counts current lessons first completed in this period.';

  @override
  String get rangeLimit => 'Choose up to 366 days.';

  @override
  String get defaultRange => 'Last 90 days';

  @override
  String get readinessTitle => 'Exam readiness';

  @override
  String get readyMet => 'Study targets met';

  @override
  String get readyMore => 'More practice needed';

  @override
  String get notEnough => 'Insufficient evidence';

  @override
  String get noSample => 'No answers recorded';

  @override
  String get lowObserved => 'Low observed accuracy';

  @override
  String get mixedObserved => 'Mixed results';

  @override
  String get steadyObserved => 'Consistently strong results';

  @override
  String get gainObserved => 'Improving results';

  @override
  String get readyNote =>
      'This study guide cannot predict an official result. Question selection and repetition affect accuracy. Scores do not establish mastery.';

  @override
  String get needPractice => 'Record at least 20 practice answers.';

  @override
  String get needMocks => 'Complete at least three mock exams.';

  @override
  String get needTopics => 'No current topics available.';

  @override
  String get belowPractice => 'Practice accuracy is below target.';

  @override
  String get belowMocks => 'The recent mock pass target is unmet.';

  @override
  String get belowCoverage =>
      'Practice more topics to reach the coverage target.';

  @override
  String get practiceStat => 'Practice accuracy';

  @override
  String get mockStat => 'Mock accuracy';

  @override
  String accuracyDetail(Object right, Object total) {
    return '$right correct out of $total';
  }

  @override
  String get practiceVolume => 'Practice answers';

  @override
  String get topicCoverage => 'Topics practised';

  @override
  String get mockPasses => 'Recent mock exams passed';

  @override
  String get targetStat => 'Target';

  @override
  String get completedMocks => 'Completed mock exams';

  @override
  String get passRate => 'Pass rate';

  @override
  String get meanScore => 'Average score';

  @override
  String get passedStat => 'Exams passed';

  @override
  String get longestStat => 'Longest streak';

  @override
  String get activeStat => 'Active days';

  @override
  String get pastArea => 'Historical area';

  @override
  String get weakNote =>
      'Concepts with low observed accuracy appear first. Each row reflects one source of answers.';

  @override
  String get areaNote =>
      'Areas can overlap. Their counts may include the same answers.';

  @override
  String get weeklyNote =>
      'Active weeks starting Monday, newest first. Boundary weeks may be partial.';

  @override
  String get focusPractice => 'Practise this area';

  @override
  String get clearFocus => 'Change practice area';

  @override
  String get priorPage => 'Previous page';

  @override
  String get morePage => 'Next page';

  @override
  String get noRecords => 'No records in this period';

  @override
  String get accountTitle => 'My account';

  @override
  String get accountId => 'Account ID';

  @override
  String get accountActive => 'Active account';

  @override
  String get accountUnknown => 'Status unavailable';

  @override
  String get accountLanguage => 'Account language';

  @override
  String get deviceLocale => 'App language on this device';

  @override
  String get regionTitle => 'Province or territory (optional)';

  @override
  String get noRegion => 'Not selected';

  @override
  String get saveProfile => 'Save account preferences';

  @override
  String get profileUpdated => 'Account preferences saved.';

  @override
  String get staleProfile =>
      'Your account changed elsewhere. Reload before editing again.';

  @override
  String get appearance => 'Appearance';

  @override
  String get systemTheme => 'System';

  @override
  String get lightTheme => 'Light';

  @override
  String get darkTheme => 'Dark';

  @override
  String get boldText => 'Prefer bold text';

  @override
  String get boldNote =>
      'Device text size and bold text settings are respected.';

  @override
  String get saveIssue => 'Device preferences could not be saved or loaded.';

  @override
  String get deviceNote =>
      'These display settings apply to everyone using this device.';

  @override
  String get learningSummary => 'Learning summary · 90 days';

  @override
  String get securityTitle => 'Account security';

  @override
  String get sessionList => 'Active sessions';

  @override
  String get thisSession => 'This session';

  @override
  String get sessionStart => 'Started';

  @override
  String get endSession => 'Revoke session';

  @override
  String get allSessions => 'Sign out of all listed sessions';

  @override
  String get sessionNote =>
      'Only session start times and identifiers are available. Revoking this session signs you out.';

  @override
  String get bulkNote =>
      'Sessions will be revoked one at a time, ending with this one. New sessions are excluded. A connection failure can leave some sessions active.';

  @override
  String get revokeNote =>
      'End access for this session? The user will need to sign in again.';

  @override
  String get checkSessions =>
      'Refresh the session list to check which sessions are still active.';

  @override
  String get noSessions => 'No active sessions returned.';

  @override
  String get cancelAction => 'Cancel';

  @override
  String get deleteTitle => 'Delete account';

  @override
  String get deletionInfo => 'Account deletion';

  @override
  String get deleteNote =>
      'This permanently closes your account. Access ends on all devices. Pending email links are cancelled. Your account, practice history, exam results and learning progress are queued for erasure. This cannot be undone.';

  @override
  String get deleteAgree =>
      'I understand that I will lose my account and learning history.';

  @override
  String get deleteConfirm => 'Confirm permanent deletion';

  @override
  String get deleteAccepted => 'Account closed. Erasure has been requested.';

  @override
  String get deleteUncertain =>
      'Deletion could not be confirmed. Check your connection and account status before trying again.';

  @override
  String get wrongProof =>
      'Check your current password and verification code if required.';

  @override
  String get otpLabel => 'Six-digit code, if required';

  @override
  String get recoverNote =>
      'Enter your account email. To finish, sign out, choose Sign in, then Forgot password and Reset password. A successful reset ends all sessions.';

  @override
  String get journey => 'Canadian citizenship journey';

  @override
  String get roadmap => 'Application roadmap';

  @override
  String get guideNote =>
      'Explore published guidance in order. Check your situation with the official sources. CitizenPath provides education only, gives no legal advice and cannot determine eligibility. Never send us identity or immigration documents.';

  @override
  String get noGuidance => 'No published guidance is currently available.';

  @override
  String get guideGone =>
      'This guide or one of its sources is no longer available. Return to the roadmap for current guidance.';

  @override
  String stepTitle(Object number) {
    return 'Step $number';
  }

  @override
  String get documentList => 'Document and task checklist';

  @override
  String get checkNote =>
      'Check marks are temporary reminders. They are never saved or submitted.';

  @override
  String get officialLink => 'Open official website';

  @override
  String get openOutside => 'This link opens outside CitizenPath.';

  @override
  String get linkFailure => 'Could not open this official link.';

  @override
  String get helpTitle => 'Help and app information';

  @override
  String get supportText =>
      'For account access, use password recovery on the sign-in screen. For connection errors, reconnect and retry. No support mailbox is configured for this development version. For citizenship questions, consult the official links in the roadmap.';

  @override
  String get appInfo =>
      'Independent Canadian citizenship study companion · Development build';

  @override
  String get legalTitle => 'Privacy and legal information';

  @override
  String get draftLabel => 'Draft for review · Not an approved policy';

  @override
  String get privacyTitle => 'Privacy information';

  @override
  String get privacyText =>
      'Signing in connects your account preferences, completed lessons, practice answers and mock exam history to your account. The app stores a session credential securely on this device. Display settings stay after sign-out. Do not provide immigration files or government identifiers. Retention and privacy terms are pending review.';

  @override
  String get termsTitle => 'Terms of use';

  @override
  String get termsText =>
      'This development version supports independent study. It does not submit applications or guarantee results. Content can change or become unavailable. Final terms are pending review.';

  @override
  String get educationTitle => 'Educational disclaimer';

  @override
  String get independenceTitle => 'Independent application';
}
