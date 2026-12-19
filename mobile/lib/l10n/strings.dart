import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:material_ui/material_ui.dart' show GlobalMaterialLocalizations;
import 'package:intl/intl.dart' as intl;

import 'strings_en.dart';
import 'strings_fr.dart';

// ignore_for_file: type=lint

/// Callers can lookup localized strings with an instance of Strings
/// returned by `Strings.of(context)`.
///
/// Applications need to include `Strings.delegate()` in their app's
/// `localizationDelegates` list, and the locales they support in the app's
/// `supportedLocales` list. For example:
///
/// ```dart
/// import 'l10n/strings.dart';
///
/// return MaterialApp(
///   localizationsDelegates: Strings.localizationsDelegates,
///   supportedLocales: Strings.supportedLocales,
///   home: MyApplicationHome(),
/// );
/// ```
///
/// ## Update pubspec.yaml
///
/// Please make sure to update your pubspec.yaml to include the following
/// packages:
///
/// ```yaml
/// dependencies:
///   # Internationalization support.
///   flutter_localizations:
///     sdk: flutter
///   intl: any # Use the pinned version from flutter_localizations
///
///   # Rest of dependencies
/// ```
///
/// ## iOS Applications
///
/// iOS applications define key application metadata, including supported
/// locales, in an Info.plist file that is built into the application bundle.
/// To configure the locales supported by your app, you’ll need to edit this
/// file.
///
/// First, open your project’s ios/Runner.xcworkspace Xcode workspace file.
/// Then, in the Project Navigator, open the Info.plist file under the Runner
/// project’s Runner folder.
///
/// Next, select the Information Property List item, select Add Item from the
/// Editor menu, then select Localizations from the pop-up menu.
///
/// Select and expand the newly-created Localizations item then, for each
/// locale your application supports, add a new item and select the locale
/// you wish to add from the pop-up menu in the Value field. This list should
/// be consistent with the languages listed in the Strings.supportedLocales
/// property.
abstract class Strings {
  Strings(String locale)
    : localeName = intl.Intl.canonicalizedLocale(locale.toString());

  final String localeName;

  static Strings? of(BuildContext context) {
    return Localizations.of<Strings>(context, Strings);
  }

  static const LocalizationsDelegate<Strings> delegate = _StringsDelegate();

  /// A list of this localizations delegate along with the default localizations
  /// delegates.
  ///
  /// Returns a list of localizations delegates containing this delegate along with
  /// GlobalMaterialLocalizations.delegates.
  ///
  /// Additional delegates can be added by appending to this list in
  /// MaterialApp. This list does not have to be used at all if a custom list
  /// of delegates is preferred or required.
  static const List<LocalizationsDelegate<dynamic>> localizationsDelegates =
      <LocalizationsDelegate<dynamic>>[
        delegate,
        ...GlobalMaterialLocalizations.delegates,
      ];

  /// A list of this localizations delegate's supported locales.
  static const List<Locale> supportedLocales = <Locale>[
    Locale('en'),
    Locale('fr'),
  ];

  /// No description provided for @brand.
  ///
  /// In en, this message translates to:
  /// **'CitizenPath'**
  String get brand;

  /// No description provided for @home.
  ///
  /// In en, this message translates to:
  /// **'Home'**
  String get home;

  /// No description provided for @study.
  ///
  /// In en, this message translates to:
  /// **'Study'**
  String get study;

  /// No description provided for @test.
  ///
  /// In en, this message translates to:
  /// **'Test'**
  String get test;

  /// No description provided for @progress.
  ///
  /// In en, this message translates to:
  /// **'Progress'**
  String get progress;

  /// No description provided for @profile.
  ///
  /// In en, this message translates to:
  /// **'Profile'**
  String get profile;

  /// No description provided for @dark.
  ///
  /// In en, this message translates to:
  /// **'Use dark theme'**
  String get dark;

  /// No description provided for @light.
  ///
  /// In en, this message translates to:
  /// **'Use light theme'**
  String get light;

  /// No description provided for @otherLanguage.
  ///
  /// In en, this message translates to:
  /// **'Français'**
  String get otherLanguage;

  /// No description provided for @languageCode.
  ///
  /// In en, this message translates to:
  /// **'FR'**
  String get languageCode;

  /// No description provided for @language.
  ///
  /// In en, this message translates to:
  /// **'Switch to French'**
  String get language;

  /// No description provided for @start.
  ///
  /// In en, this message translates to:
  /// **'Getting ready'**
  String get start;

  /// No description provided for @hero.
  ///
  /// In en, this message translates to:
  /// **'Discover\nCanada'**
  String get hero;

  /// No description provided for @eyebrow.
  ///
  /// In en, this message translates to:
  /// **'CITIZENSHIP PREP'**
  String get eyebrow;

  /// No description provided for @explore.
  ///
  /// In en, this message translates to:
  /// **'Explore'**
  String get explore;

  /// No description provided for @toolkit.
  ///
  /// In en, this message translates to:
  /// **'Your toolkit'**
  String get toolkit;

  /// No description provided for @studyTitle.
  ///
  /// In en, this message translates to:
  /// **'Study guide'**
  String get studyTitle;

  /// No description provided for @studyHint.
  ///
  /// In en, this message translates to:
  /// **'Explore chapters and topics'**
  String get studyHint;

  /// No description provided for @testTitle.
  ///
  /// In en, this message translates to:
  /// **'Test preparation'**
  String get testTitle;

  /// No description provided for @testHint.
  ///
  /// In en, this message translates to:
  /// **'Practice and timed mock tests'**
  String get testHint;

  /// No description provided for @progressTitle.
  ///
  /// In en, this message translates to:
  /// **'Learning progress'**
  String get progressTitle;

  /// No description provided for @progressHint.
  ///
  /// In en, this message translates to:
  /// **'Review activity and study goals'**
  String get progressHint;

  /// No description provided for @studyEmpty.
  ///
  /// In en, this message translates to:
  /// **'No published material is available here yet.'**
  String get studyEmpty;

  /// No description provided for @progressEmpty.
  ///
  /// In en, this message translates to:
  /// **'No activity in this period. Try another range or start studying.'**
  String get progressEmpty;

  /// No description provided for @profileHint.
  ///
  /// In en, this message translates to:
  /// **'Manage your account and this device.'**
  String get profileHint;

  /// No description provided for @disclaimer.
  ///
  /// In en, this message translates to:
  /// **'Independent study tool. Not affiliated with the Government of Canada.'**
  String get disclaimer;

  /// No description provided for @development.
  ///
  /// In en, this message translates to:
  /// **'Development'**
  String get development;

  /// No description provided for @check.
  ///
  /// In en, this message translates to:
  /// **'Check backend connection'**
  String get check;

  /// No description provided for @checking.
  ///
  /// In en, this message translates to:
  /// **'Checking connection'**
  String get checking;

  /// No description provided for @online.
  ///
  /// In en, this message translates to:
  /// **'The backend is reachable.'**
  String get online;

  /// No description provided for @offline.
  ///
  /// In en, this message translates to:
  /// **'Could not reach the backend. Check the connection and try again.'**
  String get offline;

  /// No description provided for @retry.
  ///
  /// In en, this message translates to:
  /// **'Try again'**
  String get retry;

  /// No description provided for @configError.
  ///
  /// In en, this message translates to:
  /// **'This build needs a valid server configuration.'**
  String get configError;

  /// No description provided for @missing.
  ///
  /// In en, this message translates to:
  /// **'This page is unavailable.'**
  String get missing;

  /// No description provided for @backHome.
  ///
  /// In en, this message translates to:
  /// **'Return home'**
  String get backHome;

  /// No description provided for @welcome.
  ///
  /// In en, this message translates to:
  /// **'Welcome to CitizenPath'**
  String get welcome;

  /// No description provided for @begin.
  ///
  /// In en, this message translates to:
  /// **'Get started'**
  String get begin;

  /// No description provided for @onboard.
  ///
  /// In en, this message translates to:
  /// **'Study in your language'**
  String get onboard;

  /// No description provided for @intro.
  ///
  /// In en, this message translates to:
  /// **'Prepare for Canadian citizenship at your own pace. Choose a language for the app and your registration email.'**
  String get intro;

  /// No description provided for @english.
  ///
  /// In en, this message translates to:
  /// **'English'**
  String get english;

  /// No description provided for @french.
  ///
  /// In en, this message translates to:
  /// **'French'**
  String get french;

  /// No description provided for @register.
  ///
  /// In en, this message translates to:
  /// **'Create an account'**
  String get register;

  /// No description provided for @login.
  ///
  /// In en, this message translates to:
  /// **'Sign in'**
  String get login;

  /// No description provided for @logout.
  ///
  /// In en, this message translates to:
  /// **'Sign out'**
  String get logout;

  /// No description provided for @email.
  ///
  /// In en, this message translates to:
  /// **'Email address'**
  String get email;

  /// No description provided for @password.
  ///
  /// In en, this message translates to:
  /// **'Password'**
  String get password;

  /// No description provided for @newPassword.
  ///
  /// In en, this message translates to:
  /// **'New password'**
  String get newPassword;

  /// No description provided for @showPassword.
  ///
  /// In en, this message translates to:
  /// **'Show password'**
  String get showPassword;

  /// No description provided for @hidePassword.
  ///
  /// In en, this message translates to:
  /// **'Hide password'**
  String get hidePassword;

  /// No description provided for @badEmail.
  ///
  /// In en, this message translates to:
  /// **'Enter a valid email address.'**
  String get badEmail;

  /// No description provided for @badPassword.
  ///
  /// In en, this message translates to:
  /// **'Use 12 to 256 characters.'**
  String get badPassword;

  /// No description provided for @requiredPassword.
  ///
  /// In en, this message translates to:
  /// **'Enter your password.'**
  String get requiredPassword;

  /// No description provided for @verify.
  ///
  /// In en, this message translates to:
  /// **'Verify email'**
  String get verify;

  /// No description provided for @resend.
  ///
  /// In en, this message translates to:
  /// **'Resend verification'**
  String get resend;

  /// No description provided for @resendHint.
  ///
  /// In en, this message translates to:
  /// **'Enter the email and password you used to register. A new link replaces earlier links.'**
  String get resendHint;

  /// No description provided for @forgot.
  ///
  /// In en, this message translates to:
  /// **'Forgot password?'**
  String get forgot;

  /// No description provided for @recovery.
  ///
  /// In en, this message translates to:
  /// **'Send a reset link'**
  String get recovery;

  /// No description provided for @reset.
  ///
  /// In en, this message translates to:
  /// **'Reset password'**
  String get reset;

  /// No description provided for @link.
  ///
  /// In en, this message translates to:
  /// **'Email link or token'**
  String get link;

  /// No description provided for @linkHint.
  ///
  /// In en, this message translates to:
  /// **'Paste the latest link from your email or the token after #token=.'**
  String get linkHint;

  /// No description provided for @checkMail.
  ///
  /// In en, this message translates to:
  /// **'If eligible, you’ll receive an email. Check your spam folder too.'**
  String get checkMail;

  /// No description provided for @verified.
  ///
  /// In en, this message translates to:
  /// **'Email verified. Sign in to continue.'**
  String get verified;

  /// No description provided for @passwordChanged.
  ///
  /// In en, this message translates to:
  /// **'Password updated. Sign in again.'**
  String get passwordChanged;

  /// No description provided for @badLink.
  ///
  /// In en, this message translates to:
  /// **'This link is invalid or expired. Request a new one.'**
  String get badLink;

  /// No description provided for @badLogin.
  ///
  /// In en, this message translates to:
  /// **'Check your email and password and make sure your address is verified.'**
  String get badLogin;

  /// No description provided for @busyServer.
  ///
  /// In en, this message translates to:
  /// **'Too many requests. Try again later.'**
  String get busyServer;

  /// No description provided for @serviceError.
  ///
  /// In en, this message translates to:
  /// **'We couldn’t complete this request. Please try again.'**
  String get serviceError;

  /// No description provided for @invalidInput.
  ///
  /// In en, this message translates to:
  /// **'Check your entries and try again.'**
  String get invalidInput;

  /// No description provided for @storageError.
  ///
  /// In en, this message translates to:
  /// **'Secure storage is unavailable. Unlock your device and try again.'**
  String get storageError;

  /// No description provided for @expired.
  ///
  /// In en, this message translates to:
  /// **'Your session ended. Sign in again.'**
  String get expired;

  /// No description provided for @localOnly.
  ///
  /// In en, this message translates to:
  /// **'Signed out on this device. Server sign-out could not be confirmed.'**
  String get localOnly;

  /// No description provided for @forget.
  ///
  /// In en, this message translates to:
  /// **'Clear this device’s session'**
  String get forget;

  /// No description provided for @guestStudy.
  ///
  /// In en, this message translates to:
  /// **'Browse lessons as a guest'**
  String get guestStudy;

  /// No description provided for @guestHint.
  ///
  /// In en, this message translates to:
  /// **'Sign in to save your progress'**
  String get guestHint;

  /// No description provided for @chapters.
  ///
  /// In en, this message translates to:
  /// **'Chapters'**
  String get chapters;

  /// No description provided for @topics.
  ///
  /// In en, this message translates to:
  /// **'Topics'**
  String get topics;

  /// No description provided for @lessons.
  ///
  /// In en, this message translates to:
  /// **'Lessons'**
  String get lessons;

  /// No description provided for @searchTitles.
  ///
  /// In en, this message translates to:
  /// **'Search these titles'**
  String get searchTitles;

  /// No description provided for @noResults.
  ///
  /// In en, this message translates to:
  /// **'No matching titles. Try another search.'**
  String get noResults;

  /// No description provided for @unavailableLesson.
  ///
  /// In en, this message translates to:
  /// **'This version is no longer available. Return to the library for current lessons.'**
  String get unavailableLesson;

  /// No description provided for @sources.
  ///
  /// In en, this message translates to:
  /// **'Sources'**
  String get sources;

  /// No description provided for @finishLesson.
  ///
  /// In en, this message translates to:
  /// **'Mark as complete'**
  String get finishLesson;

  /// No description provided for @doneLesson.
  ///
  /// In en, this message translates to:
  /// **'Completed'**
  String get doneLesson;

  /// No description provided for @previousLesson.
  ///
  /// In en, this message translates to:
  /// **'Previous lesson'**
  String get previousLesson;

  /// No description provided for @nextLesson.
  ///
  /// In en, this message translates to:
  /// **'Next lesson'**
  String get nextLesson;

  /// No description provided for @library.
  ///
  /// In en, this message translates to:
  /// **'Study library'**
  String get library;

  /// No description provided for @returning.
  ///
  /// In en, this message translates to:
  /// **'Welcome back'**
  String get returning;

  /// No description provided for @firstStudy.
  ///
  /// In en, this message translates to:
  /// **'Ready to start?'**
  String get firstStudy;

  /// No description provided for @continueStudy.
  ///
  /// In en, this message translates to:
  /// **'Continue learning'**
  String get continueStudy;

  /// No description provided for @recentStudy.
  ///
  /// In en, this message translates to:
  /// **'Recent activity'**
  String get recentStudy;

  /// No description provided for @streak.
  ///
  /// In en, this message translates to:
  /// **'Current streak'**
  String get streak;

  /// No description provided for @reviewAreas.
  ///
  /// In en, this message translates to:
  /// **'Areas to review'**
  String get reviewAreas;

  /// No description provided for @nothingWeak.
  ///
  /// In en, this message translates to:
  /// **'No current areas flagged in this summary.'**
  String get nothingWeak;

  /// No description provided for @noActivity.
  ///
  /// In en, this message translates to:
  /// **'Your activity will appear here as you study.'**
  String get noActivity;

  /// No description provided for @window.
  ///
  /// In en, this message translates to:
  /// **'Last 90 days · UTC'**
  String get window;

  /// No description provided for @practiceLink.
  ///
  /// In en, this message translates to:
  /// **'Practice questions'**
  String get practiceLink;

  /// No description provided for @mockLink.
  ///
  /// In en, this message translates to:
  /// **'Mock exam'**
  String get mockLink;

  /// No description provided for @refreshData.
  ///
  /// In en, this message translates to:
  /// **'Refresh'**
  String get refreshData;

  /// No description provided for @lessonCount.
  ///
  /// In en, this message translates to:
  /// **'{done} of {total} lessons complete'**
  String lessonCount(Object done, Object total);

  /// No description provided for @dayCount.
  ///
  /// In en, this message translates to:
  /// **'{days, plural, =0{0 days} =1{1 day} other{{days} days}}'**
  String dayCount(num days);

  /// No description provided for @eventCount.
  ///
  /// In en, this message translates to:
  /// **'Activities: {events} · Lessons: {lessons}'**
  String eventCount(Object events, Object lessons);

  /// No description provided for @noLessons.
  ///
  /// In en, this message translates to:
  /// **'No current lessons'**
  String get noLessons;

  /// No description provided for @progressUnavailable.
  ///
  /// In en, this message translates to:
  /// **'Progress unavailable'**
  String get progressUnavailable;

  /// No description provided for @unfinished.
  ///
  /// In en, this message translates to:
  /// **'Unfinished'**
  String get unfinished;

  /// No description provided for @practiceHint.
  ///
  /// In en, this message translates to:
  /// **'Review one question at a time'**
  String get practiceHint;

  /// No description provided for @mockHint.
  ///
  /// In en, this message translates to:
  /// **'Prepare for a timed session'**
  String get mockHint;

  /// No description provided for @guestPractice.
  ///
  /// In en, this message translates to:
  /// **'Practise as a guest'**
  String get guestPractice;

  /// No description provided for @practiceTitle.
  ///
  /// In en, this message translates to:
  /// **'Practice'**
  String get practiceTitle;

  /// No description provided for @chooseScope.
  ///
  /// In en, this message translates to:
  /// **'Choose what to practise'**
  String get chooseScope;

  /// No description provided for @allScope.
  ///
  /// In en, this message translates to:
  /// **'All chapters'**
  String get allScope;

  /// No description provided for @chapterScope.
  ///
  /// In en, this message translates to:
  /// **'By chapter'**
  String get chapterScope;

  /// No description provided for @topicScope.
  ///
  /// In en, this message translates to:
  /// **'By topic'**
  String get topicScope;

  /// No description provided for @difficulty.
  ///
  /// In en, this message translates to:
  /// **'Difficulty'**
  String get difficulty;

  /// No description provided for @anyDifficulty.
  ///
  /// In en, this message translates to:
  /// **'All levels'**
  String get anyDifficulty;

  /// No description provided for @introductory.
  ///
  /// In en, this message translates to:
  /// **'Introductory'**
  String get introductory;

  /// No description provided for @intermediate.
  ///
  /// In en, this message translates to:
  /// **'Intermediate'**
  String get intermediate;

  /// No description provided for @advanced.
  ///
  /// In en, this message translates to:
  /// **'Advanced'**
  String get advanced;

  /// No description provided for @howMany.
  ///
  /// In en, this message translates to:
  /// **'Number of questions'**
  String get howMany;

  /// No description provided for @rangeHint.
  ///
  /// In en, this message translates to:
  /// **'Enter a number from 1 to 50.'**
  String get rangeHint;

  /// No description provided for @startPractice.
  ///
  /// In en, this message translates to:
  /// **'Start practice'**
  String get startPractice;

  /// No description provided for @guestPolicy.
  ///
  /// In en, this message translates to:
  /// **'Guest practice lasts up to two hours. Keep this app open to continue. Results are not saved to an account.'**
  String get guestPolicy;

  /// No description provided for @practiceLanguage.
  ///
  /// In en, this message translates to:
  /// **'Questions and feedback stay in the language you start with.'**
  String get practiceLanguage;

  /// No description provided for @pastPractice.
  ///
  /// In en, this message translates to:
  /// **'Practice history'**
  String get pastPractice;

  /// No description provided for @noPractice.
  ///
  /// In en, this message translates to:
  /// **'Your practice sessions will appear here.'**
  String get noPractice;

  /// No description provided for @resumePractice.
  ///
  /// In en, this message translates to:
  /// **'Resume'**
  String get resumePractice;

  /// No description provided for @earlierPractice.
  ///
  /// In en, this message translates to:
  /// **'Older sessions'**
  String get earlierPractice;

  /// No description provided for @laterPractice.
  ///
  /// In en, this message translates to:
  /// **'Newer sessions'**
  String get laterPractice;

  /// No description provided for @practicePosition.
  ///
  /// In en, this message translates to:
  /// **'Question {number} of {total}'**
  String practicePosition(Object number, Object total);

  /// No description provided for @chooseOne.
  ///
  /// In en, this message translates to:
  /// **'Choose one answer'**
  String get chooseOne;

  /// No description provided for @trueFalse.
  ///
  /// In en, this message translates to:
  /// **'True or false'**
  String get trueFalse;

  /// No description provided for @checkAnswer.
  ///
  /// In en, this message translates to:
  /// **'Submit answer'**
  String get checkAnswer;

  /// No description provided for @right.
  ///
  /// In en, this message translates to:
  /// **'Correct'**
  String get right;

  /// No description provided for @wrong.
  ///
  /// In en, this message translates to:
  /// **'Incorrect'**
  String get wrong;

  /// No description provided for @answerLabel.
  ///
  /// In en, this message translates to:
  /// **'Correct answer'**
  String get answerLabel;

  /// No description provided for @chosenLabel.
  ///
  /// In en, this message translates to:
  /// **'Your answer'**
  String get chosenLabel;

  /// No description provided for @why.
  ///
  /// In en, this message translates to:
  /// **'Explanation'**
  String get why;

  /// No description provided for @nextPrompt.
  ///
  /// In en, this message translates to:
  /// **'Next question'**
  String get nextPrompt;

  /// No description provided for @summaryAction.
  ///
  /// In en, this message translates to:
  /// **'View summary'**
  String get summaryAction;

  /// No description provided for @finishedPractice.
  ///
  /// In en, this message translates to:
  /// **'Practice complete'**
  String get finishedPractice;

  /// No description provided for @resultLabel.
  ///
  /// In en, this message translates to:
  /// **'{right} correct out of {count} answered'**
  String resultLabel(Object count, Object right);

  /// No description provided for @answeredLabel.
  ///
  /// In en, this message translates to:
  /// **'{count} of {total} answered'**
  String answeredLabel(Object count, Object total);

  /// No description provided for @newPractice.
  ///
  /// In en, this message translates to:
  /// **'New session'**
  String get newPractice;

  /// No description provided for @leavePractice.
  ///
  /// In en, this message translates to:
  /// **'Leave this session'**
  String get leavePractice;

  /// No description provided for @leaveGuest.
  ///
  /// In en, this message translates to:
  /// **'Leaving discards this guest session. You can stay and finish it now.'**
  String get leaveGuest;

  /// No description provided for @leaveMember.
  ///
  /// In en, this message translates to:
  /// **'You can resume from practice history. Any feedback still waiting for a retry may be lost.'**
  String get leaveMember;

  /// No description provided for @keepGoing.
  ///
  /// In en, this message translates to:
  /// **'Keep practising'**
  String get keepGoing;

  /// No description provided for @noQuestions.
  ///
  /// In en, this message translates to:
  /// **'There aren’t enough published questions for this selection. Try fewer questions or broader filters.'**
  String get noQuestions;

  /// No description provided for @practiceGone.
  ///
  /// In en, this message translates to:
  /// **'This session has expired or is unavailable. Start a new session.'**
  String get practiceGone;

  /// No description provided for @questionGone.
  ///
  /// In en, this message translates to:
  /// **'This question or one of its sources is no longer available. Start a new session.'**
  String get questionGone;

  /// No description provided for @turnChanged.
  ///
  /// In en, this message translates to:
  /// **'The session changed. Check your history or start again.'**
  String get turnChanged;

  /// No description provided for @retryAnswer.
  ///
  /// In en, this message translates to:
  /// **'Retry the same answer'**
  String get retryAnswer;

  /// No description provided for @creationUnknown.
  ///
  /// In en, this message translates to:
  /// **'The request may have reached the server. Starting again creates a separate session.'**
  String get creationUnknown;

  /// No description provided for @historyDetail.
  ///
  /// In en, this message translates to:
  /// **'Session details'**
  String get historyDetail;

  /// No description provided for @practiceDone.
  ///
  /// In en, this message translates to:
  /// **'Completed'**
  String get practiceDone;

  /// No description provided for @practiceOpen.
  ///
  /// In en, this message translates to:
  /// **'In progress'**
  String get practiceOpen;

  /// No description provided for @partialResults.
  ///
  /// In en, this message translates to:
  /// **'Some results are missing here. Check your practice history.'**
  String get partialResults;

  /// No description provided for @examIntro.
  ///
  /// In en, this message translates to:
  /// **'Rehearse under a continuous timer. Your results are for study only.'**
  String get examIntro;

  /// No description provided for @examInstructions.
  ///
  /// In en, this message translates to:
  /// **'Exam instructions'**
  String get examInstructions;

  /// No description provided for @examHistory.
  ///
  /// In en, this message translates to:
  /// **'Exam history'**
  String get examHistory;

  /// No description provided for @examEmpty.
  ///
  /// In en, this message translates to:
  /// **'No mock exams yet.'**
  String get examEmpty;

  /// No description provided for @examLanguage.
  ///
  /// In en, this message translates to:
  /// **'Question language'**
  String get examLanguage;

  /// No description provided for @examDetails.
  ///
  /// In en, this message translates to:
  /// **'{count} questions · {duration} (min:sec)'**
  String examDetails(Object count, Object duration);

  /// No description provided for @examTarget.
  ///
  /// In en, this message translates to:
  /// **'Correct answers required: {threshold}'**
  String examTarget(Object threshold);

  /// No description provided for @examRules.
  ///
  /// In en, this message translates to:
  /// **'The timer keeps running if you leave or lose connection. Only answers saved by the server count. You may change them before submission. Unanswered questions count as incorrect.'**
  String get examRules;

  /// No description provided for @examFlagsHint.
  ///
  /// In en, this message translates to:
  /// **'Review flags stay on this device until the app closes.'**
  String get examFlagsHint;

  /// No description provided for @examStart.
  ///
  /// In en, this message translates to:
  /// **'Start timed exam'**
  String get examStart;

  /// No description provided for @examResume.
  ///
  /// In en, this message translates to:
  /// **'Resume exam'**
  String get examResume;

  /// No description provided for @examUnavailable.
  ///
  /// In en, this message translates to:
  /// **'The exam or its approved question set is unavailable. Try again later.'**
  String get examUnavailable;

  /// No description provided for @examReturn.
  ///
  /// In en, this message translates to:
  /// **'Return to exam home'**
  String get examReturn;

  /// No description provided for @examExit.
  ///
  /// In en, this message translates to:
  /// **'Leave exam. Time keeps running.'**
  String get examExit;

  /// No description provided for @examRemaining.
  ///
  /// In en, this message translates to:
  /// **'Time remaining: {time}'**
  String examRemaining(Object time);

  /// No description provided for @examWarning.
  ///
  /// In en, this message translates to:
  /// **'Time is running low'**
  String get examWarning;

  /// No description provided for @examExpired.
  ///
  /// In en, this message translates to:
  /// **'Time is up. Answers are locked. Waiting for the server to confirm the result.'**
  String get examExpired;

  /// No description provided for @examSaving.
  ///
  /// In en, this message translates to:
  /// **'Saving…'**
  String get examSaving;

  /// No description provided for @examSaved.
  ///
  /// In en, this message translates to:
  /// **'Saved on server'**
  String get examSaved;

  /// No description provided for @examUnsynced.
  ///
  /// In en, this message translates to:
  /// **'Save unconfirmed. Reconnect to check the server before continuing.'**
  String get examUnsynced;

  /// No description provided for @examChanged.
  ///
  /// In en, this message translates to:
  /// **'Answers changed elsewhere. Review the latest server answers.'**
  String get examChanged;

  /// No description provided for @examNotSaved.
  ///
  /// In en, this message translates to:
  /// **'Your change was not saved. The current server answer is shown.'**
  String get examNotSaved;

  /// No description provided for @examPick.
  ///
  /// In en, this message translates to:
  /// **'Select an answer to save it.'**
  String get examPick;

  /// No description provided for @examMark.
  ///
  /// In en, this message translates to:
  /// **'Mark for review'**
  String get examMark;

  /// No description provided for @examUnmark.
  ///
  /// In en, this message translates to:
  /// **'Remove review flag'**
  String get examUnmark;

  /// No description provided for @examPrevious.
  ///
  /// In en, this message translates to:
  /// **'Previous question'**
  String get examPrevious;

  /// No description provided for @examReview.
  ///
  /// In en, this message translates to:
  /// **'Review answers'**
  String get examReview;

  /// No description provided for @examAnswered.
  ///
  /// In en, this message translates to:
  /// **'Answered'**
  String get examAnswered;

  /// No description provided for @examBlank.
  ///
  /// In en, this message translates to:
  /// **'Unanswered'**
  String get examBlank;

  /// No description provided for @examFlagged.
  ///
  /// In en, this message translates to:
  /// **'Marked for review'**
  String get examFlagged;

  /// No description provided for @examSubmit.
  ///
  /// In en, this message translates to:
  /// **'Submit exam'**
  String get examSubmit;

  /// No description provided for @examConfirm.
  ///
  /// In en, this message translates to:
  /// **'Submit saved answers?'**
  String get examConfirm;

  /// No description provided for @examFinal.
  ///
  /// In en, this message translates to:
  /// **'This ends your exam. You cannot change your answers afterwards.'**
  String get examFinal;

  /// No description provided for @examCancel.
  ///
  /// In en, this message translates to:
  /// **'Back to review'**
  String get examCancel;

  /// No description provided for @examUnavailableQuestion.
  ///
  /// In en, this message translates to:
  /// **'A question is unavailable. Ask the server to check this attempt before continuing.'**
  String get examUnavailableQuestion;

  /// No description provided for @examSettle.
  ///
  /// In en, this message translates to:
  /// **'Check attempt'**
  String get examSettle;

  /// No description provided for @examInvalid.
  ///
  /// In en, this message translates to:
  /// **'Exam invalidated'**
  String get examInvalid;

  /// No description provided for @examInvalidHint.
  ///
  /// In en, this message translates to:
  /// **'The question set could not be verified. No score was recorded.'**
  String get examInvalidHint;

  /// No description provided for @examResult.
  ///
  /// In en, this message translates to:
  /// **'Exam result'**
  String get examResult;

  /// No description provided for @examPass.
  ///
  /// In en, this message translates to:
  /// **'Target reached'**
  String get examPass;

  /// No description provided for @examFail.
  ///
  /// In en, this message translates to:
  /// **'Below target'**
  String get examFail;

  /// No description provided for @examTimeout.
  ///
  /// In en, this message translates to:
  /// **'Finalized at the time limit'**
  String get examTimeout;

  /// No description provided for @examManual.
  ///
  /// In en, this message translates to:
  /// **'Submitted manually'**
  String get examManual;

  /// No description provided for @examTaken.
  ///
  /// In en, this message translates to:
  /// **'Time taken: {duration}'**
  String examTaken(Object duration);

  /// No description provided for @examNoReview.
  ///
  /// In en, this message translates to:
  /// **'Detailed review is unavailable for this attempt.'**
  String get examNoReview;

  /// No description provided for @examSync.
  ///
  /// In en, this message translates to:
  /// **'Check saved answers'**
  String get examSync;

  /// No description provided for @examWaiting.
  ///
  /// In en, this message translates to:
  /// **'The request could not be confirmed. Check the server before trying again.'**
  String get examWaiting;

  /// No description provided for @examChoice.
  ///
  /// In en, this message translates to:
  /// **'Multiple choice'**
  String get examChoice;

  /// No description provided for @examAnswerKey.
  ///
  /// In en, this message translates to:
  /// **'Expected answer'**
  String get examAnswerKey;

  /// No description provided for @overviewTab.
  ///
  /// In en, this message translates to:
  /// **'Overview'**
  String get overviewTab;

  /// No description provided for @conceptTab.
  ///
  /// In en, this message translates to:
  /// **'Concepts'**
  String get conceptTab;

  /// No description provided for @weeklyTab.
  ///
  /// In en, this message translates to:
  /// **'Weekly trends'**
  String get weeklyTab;

  /// No description provided for @dailyTab.
  ///
  /// In en, this message translates to:
  /// **'Daily activity'**
  String get dailyTab;

  /// No description provided for @missedTab.
  ///
  /// In en, this message translates to:
  /// **'Missed questions'**
  String get missedTab;

  /// No description provided for @missedEmpty.
  ///
  /// In en, this message translates to:
  /// **'No missed practice questions available in this period.'**
  String get missedEmpty;

  /// No description provided for @recallNote.
  ///
  /// In en, this message translates to:
  /// **'Recall only. Your choice stays on this screen and is never graded. Practice uses a separate selection of questions.'**
  String get recallNote;

  /// No description provided for @dateFilter.
  ///
  /// In en, this message translates to:
  /// **'Study period'**
  String get dateFilter;

  /// No description provided for @rangeNote.
  ///
  /// In en, this message translates to:
  /// **'Dates include both endpoints in UTC. Lesson progress counts current lessons first completed in this period.'**
  String get rangeNote;

  /// No description provided for @rangeLimit.
  ///
  /// In en, this message translates to:
  /// **'Choose up to 366 days.'**
  String get rangeLimit;

  /// No description provided for @defaultRange.
  ///
  /// In en, this message translates to:
  /// **'Last 90 days'**
  String get defaultRange;

  /// No description provided for @readinessTitle.
  ///
  /// In en, this message translates to:
  /// **'Exam readiness'**
  String get readinessTitle;

  /// No description provided for @readyMet.
  ///
  /// In en, this message translates to:
  /// **'Study targets met'**
  String get readyMet;

  /// No description provided for @readyMore.
  ///
  /// In en, this message translates to:
  /// **'More practice needed'**
  String get readyMore;

  /// No description provided for @notEnough.
  ///
  /// In en, this message translates to:
  /// **'Insufficient evidence'**
  String get notEnough;

  /// No description provided for @noSample.
  ///
  /// In en, this message translates to:
  /// **'No answers recorded'**
  String get noSample;

  /// No description provided for @lowObserved.
  ///
  /// In en, this message translates to:
  /// **'Low observed accuracy'**
  String get lowObserved;

  /// No description provided for @mixedObserved.
  ///
  /// In en, this message translates to:
  /// **'Mixed results'**
  String get mixedObserved;

  /// No description provided for @steadyObserved.
  ///
  /// In en, this message translates to:
  /// **'Consistently strong results'**
  String get steadyObserved;

  /// No description provided for @gainObserved.
  ///
  /// In en, this message translates to:
  /// **'Improving results'**
  String get gainObserved;

  /// No description provided for @readyNote.
  ///
  /// In en, this message translates to:
  /// **'This study guide cannot predict an official result. Question selection and repetition affect accuracy. Scores do not establish mastery.'**
  String get readyNote;

  /// No description provided for @needPractice.
  ///
  /// In en, this message translates to:
  /// **'Record at least 20 practice answers.'**
  String get needPractice;

  /// No description provided for @needMocks.
  ///
  /// In en, this message translates to:
  /// **'Complete at least three mock exams.'**
  String get needMocks;

  /// No description provided for @needTopics.
  ///
  /// In en, this message translates to:
  /// **'No current topics available.'**
  String get needTopics;

  /// No description provided for @belowPractice.
  ///
  /// In en, this message translates to:
  /// **'Practice accuracy is below target.'**
  String get belowPractice;

  /// No description provided for @belowMocks.
  ///
  /// In en, this message translates to:
  /// **'The recent mock pass target is unmet.'**
  String get belowMocks;

  /// No description provided for @belowCoverage.
  ///
  /// In en, this message translates to:
  /// **'Practice more topics to reach the coverage target.'**
  String get belowCoverage;

  /// No description provided for @practiceStat.
  ///
  /// In en, this message translates to:
  /// **'Practice accuracy'**
  String get practiceStat;

  /// No description provided for @mockStat.
  ///
  /// In en, this message translates to:
  /// **'Mock accuracy'**
  String get mockStat;

  /// No description provided for @accuracyDetail.
  ///
  /// In en, this message translates to:
  /// **'{right} correct out of {total}'**
  String accuracyDetail(Object right, Object total);

  /// No description provided for @practiceVolume.
  ///
  /// In en, this message translates to:
  /// **'Practice answers'**
  String get practiceVolume;

  /// No description provided for @topicCoverage.
  ///
  /// In en, this message translates to:
  /// **'Topics practised'**
  String get topicCoverage;

  /// No description provided for @mockPasses.
  ///
  /// In en, this message translates to:
  /// **'Recent mock exams passed'**
  String get mockPasses;

  /// No description provided for @targetStat.
  ///
  /// In en, this message translates to:
  /// **'Target'**
  String get targetStat;

  /// No description provided for @completedMocks.
  ///
  /// In en, this message translates to:
  /// **'Completed mock exams'**
  String get completedMocks;

  /// No description provided for @passRate.
  ///
  /// In en, this message translates to:
  /// **'Pass rate'**
  String get passRate;

  /// No description provided for @meanScore.
  ///
  /// In en, this message translates to:
  /// **'Average score'**
  String get meanScore;

  /// No description provided for @passedStat.
  ///
  /// In en, this message translates to:
  /// **'Exams passed'**
  String get passedStat;

  /// No description provided for @longestStat.
  ///
  /// In en, this message translates to:
  /// **'Longest streak'**
  String get longestStat;

  /// No description provided for @activeStat.
  ///
  /// In en, this message translates to:
  /// **'Active days'**
  String get activeStat;

  /// No description provided for @pastArea.
  ///
  /// In en, this message translates to:
  /// **'Historical area'**
  String get pastArea;

  /// No description provided for @weakNote.
  ///
  /// In en, this message translates to:
  /// **'Concepts with low observed accuracy appear first. Each row reflects one source of answers.'**
  String get weakNote;

  /// No description provided for @areaNote.
  ///
  /// In en, this message translates to:
  /// **'Areas can overlap. Their counts may include the same answers.'**
  String get areaNote;

  /// No description provided for @weeklyNote.
  ///
  /// In en, this message translates to:
  /// **'Active weeks starting Monday, newest first. Boundary weeks may be partial.'**
  String get weeklyNote;

  /// No description provided for @focusPractice.
  ///
  /// In en, this message translates to:
  /// **'Practise this area'**
  String get focusPractice;

  /// No description provided for @clearFocus.
  ///
  /// In en, this message translates to:
  /// **'Change practice area'**
  String get clearFocus;

  /// No description provided for @priorPage.
  ///
  /// In en, this message translates to:
  /// **'Previous page'**
  String get priorPage;

  /// No description provided for @morePage.
  ///
  /// In en, this message translates to:
  /// **'Next page'**
  String get morePage;

  /// No description provided for @noRecords.
  ///
  /// In en, this message translates to:
  /// **'No records in this period'**
  String get noRecords;

  /// No description provided for @accountTitle.
  ///
  /// In en, this message translates to:
  /// **'My account'**
  String get accountTitle;

  /// No description provided for @accountId.
  ///
  /// In en, this message translates to:
  /// **'Account ID'**
  String get accountId;

  /// No description provided for @accountActive.
  ///
  /// In en, this message translates to:
  /// **'Active account'**
  String get accountActive;

  /// No description provided for @accountUnknown.
  ///
  /// In en, this message translates to:
  /// **'Status unavailable'**
  String get accountUnknown;

  /// No description provided for @accountLanguage.
  ///
  /// In en, this message translates to:
  /// **'Account language'**
  String get accountLanguage;

  /// No description provided for @deviceLocale.
  ///
  /// In en, this message translates to:
  /// **'App language on this device'**
  String get deviceLocale;

  /// No description provided for @regionTitle.
  ///
  /// In en, this message translates to:
  /// **'Province or territory (optional)'**
  String get regionTitle;

  /// No description provided for @noRegion.
  ///
  /// In en, this message translates to:
  /// **'Not selected'**
  String get noRegion;

  /// No description provided for @saveProfile.
  ///
  /// In en, this message translates to:
  /// **'Save account preferences'**
  String get saveProfile;

  /// No description provided for @profileUpdated.
  ///
  /// In en, this message translates to:
  /// **'Account preferences saved.'**
  String get profileUpdated;

  /// No description provided for @staleProfile.
  ///
  /// In en, this message translates to:
  /// **'Your account changed elsewhere. Reload before editing again.'**
  String get staleProfile;

  /// No description provided for @appearance.
  ///
  /// In en, this message translates to:
  /// **'Appearance'**
  String get appearance;

  /// No description provided for @systemTheme.
  ///
  /// In en, this message translates to:
  /// **'System'**
  String get systemTheme;

  /// No description provided for @lightTheme.
  ///
  /// In en, this message translates to:
  /// **'Light'**
  String get lightTheme;

  /// No description provided for @darkTheme.
  ///
  /// In en, this message translates to:
  /// **'Dark'**
  String get darkTheme;

  /// No description provided for @boldText.
  ///
  /// In en, this message translates to:
  /// **'Prefer bold text'**
  String get boldText;

  /// No description provided for @boldNote.
  ///
  /// In en, this message translates to:
  /// **'Device text size and bold text settings are respected.'**
  String get boldNote;

  /// No description provided for @saveIssue.
  ///
  /// In en, this message translates to:
  /// **'Device preferences could not be saved or loaded.'**
  String get saveIssue;

  /// No description provided for @deviceNote.
  ///
  /// In en, this message translates to:
  /// **'These display settings apply to everyone using this device.'**
  String get deviceNote;

  /// No description provided for @learningSummary.
  ///
  /// In en, this message translates to:
  /// **'Learning summary · 90 days'**
  String get learningSummary;

  /// No description provided for @securityTitle.
  ///
  /// In en, this message translates to:
  /// **'Account security'**
  String get securityTitle;

  /// No description provided for @sessionList.
  ///
  /// In en, this message translates to:
  /// **'Active sessions'**
  String get sessionList;

  /// No description provided for @thisSession.
  ///
  /// In en, this message translates to:
  /// **'This session'**
  String get thisSession;

  /// No description provided for @sessionStart.
  ///
  /// In en, this message translates to:
  /// **'Started'**
  String get sessionStart;

  /// No description provided for @endSession.
  ///
  /// In en, this message translates to:
  /// **'Revoke session'**
  String get endSession;

  /// No description provided for @allSessions.
  ///
  /// In en, this message translates to:
  /// **'Sign out of all listed sessions'**
  String get allSessions;

  /// No description provided for @sessionNote.
  ///
  /// In en, this message translates to:
  /// **'Only session start times and identifiers are available. Revoking this session signs you out.'**
  String get sessionNote;

  /// No description provided for @bulkNote.
  ///
  /// In en, this message translates to:
  /// **'Sessions will be revoked one at a time, ending with this one. New sessions are excluded. A connection failure can leave some sessions active.'**
  String get bulkNote;

  /// No description provided for @revokeNote.
  ///
  /// In en, this message translates to:
  /// **'End access for this session? The user will need to sign in again.'**
  String get revokeNote;

  /// No description provided for @checkSessions.
  ///
  /// In en, this message translates to:
  /// **'Refresh the session list to check which sessions are still active.'**
  String get checkSessions;

  /// No description provided for @noSessions.
  ///
  /// In en, this message translates to:
  /// **'No active sessions returned.'**
  String get noSessions;

  /// No description provided for @cancelAction.
  ///
  /// In en, this message translates to:
  /// **'Cancel'**
  String get cancelAction;

  /// No description provided for @deleteTitle.
  ///
  /// In en, this message translates to:
  /// **'Delete account'**
  String get deleteTitle;

  /// No description provided for @deletionInfo.
  ///
  /// In en, this message translates to:
  /// **'Account deletion'**
  String get deletionInfo;

  /// No description provided for @deleteNote.
  ///
  /// In en, this message translates to:
  /// **'This permanently closes your account. Access ends on all devices. Pending email links are cancelled. Your account, practice history, exam results and learning progress are queued for erasure. This cannot be undone.'**
  String get deleteNote;

  /// No description provided for @deleteAgree.
  ///
  /// In en, this message translates to:
  /// **'I understand that I will lose my account and learning history.'**
  String get deleteAgree;

  /// No description provided for @deleteConfirm.
  ///
  /// In en, this message translates to:
  /// **'Confirm permanent deletion'**
  String get deleteConfirm;

  /// No description provided for @deleteAccepted.
  ///
  /// In en, this message translates to:
  /// **'Account closed. Erasure has been requested.'**
  String get deleteAccepted;

  /// No description provided for @deleteUncertain.
  ///
  /// In en, this message translates to:
  /// **'Deletion could not be confirmed. Check your connection and account status before trying again.'**
  String get deleteUncertain;

  /// No description provided for @wrongProof.
  ///
  /// In en, this message translates to:
  /// **'Check your current password and verification code if required.'**
  String get wrongProof;

  /// No description provided for @otpLabel.
  ///
  /// In en, this message translates to:
  /// **'Six-digit code, if required'**
  String get otpLabel;

  /// No description provided for @recoverNote.
  ///
  /// In en, this message translates to:
  /// **'Enter your account email. To finish, sign out, choose Sign in, then Forgot password and Reset password. A successful reset ends all sessions.'**
  String get recoverNote;

  /// No description provided for @journey.
  ///
  /// In en, this message translates to:
  /// **'Canadian citizenship journey'**
  String get journey;

  /// No description provided for @roadmap.
  ///
  /// In en, this message translates to:
  /// **'Application roadmap'**
  String get roadmap;

  /// No description provided for @guideNote.
  ///
  /// In en, this message translates to:
  /// **'Explore published guidance in order. Check your situation with the official sources. CitizenPath provides education only, gives no legal advice and cannot determine eligibility. Never send us identity or immigration documents.'**
  String get guideNote;

  /// No description provided for @noGuidance.
  ///
  /// In en, this message translates to:
  /// **'No published guidance is currently available.'**
  String get noGuidance;

  /// No description provided for @guideGone.
  ///
  /// In en, this message translates to:
  /// **'This guide or one of its sources is no longer available. Return to the roadmap for current guidance.'**
  String get guideGone;

  /// No description provided for @stepTitle.
  ///
  /// In en, this message translates to:
  /// **'Step {number}'**
  String stepTitle(Object number);

  /// No description provided for @documentList.
  ///
  /// In en, this message translates to:
  /// **'Document and task checklist'**
  String get documentList;

  /// No description provided for @checkNote.
  ///
  /// In en, this message translates to:
  /// **'Check marks are temporary reminders. They are never saved or submitted.'**
  String get checkNote;

  /// No description provided for @officialLink.
  ///
  /// In en, this message translates to:
  /// **'Open official website'**
  String get officialLink;

  /// No description provided for @openOutside.
  ///
  /// In en, this message translates to:
  /// **'This link opens outside CitizenPath.'**
  String get openOutside;

  /// No description provided for @linkFailure.
  ///
  /// In en, this message translates to:
  /// **'Could not open this official link.'**
  String get linkFailure;

  /// No description provided for @helpTitle.
  ///
  /// In en, this message translates to:
  /// **'Help and app information'**
  String get helpTitle;

  /// No description provided for @supportText.
  ///
  /// In en, this message translates to:
  /// **'For account access, use password recovery on the sign-in screen. For connection errors, reconnect and retry. No support mailbox is configured for this development version. For citizenship questions, consult the official links in the roadmap.'**
  String get supportText;

  /// No description provided for @appInfo.
  ///
  /// In en, this message translates to:
  /// **'Independent Canadian citizenship study companion · Development build'**
  String get appInfo;

  /// No description provided for @legalTitle.
  ///
  /// In en, this message translates to:
  /// **'Privacy and legal information'**
  String get legalTitle;

  /// No description provided for @draftLabel.
  ///
  /// In en, this message translates to:
  /// **'Draft for review · Not an approved policy'**
  String get draftLabel;

  /// No description provided for @privacyTitle.
  ///
  /// In en, this message translates to:
  /// **'Privacy information'**
  String get privacyTitle;

  /// No description provided for @privacyText.
  ///
  /// In en, this message translates to:
  /// **'Signing in connects your account preferences, completed lessons, practice answers and mock exam history to your account. The app stores a session credential securely on this device. Display settings stay after sign-out. Do not provide immigration files or government identifiers. Retention and privacy terms are pending review.'**
  String get privacyText;

  /// No description provided for @termsTitle.
  ///
  /// In en, this message translates to:
  /// **'Terms of use'**
  String get termsTitle;

  /// No description provided for @termsText.
  ///
  /// In en, this message translates to:
  /// **'This development version supports independent study. It does not submit applications or guarantee results. Content can change or become unavailable. Final terms are pending review.'**
  String get termsText;

  /// No description provided for @educationTitle.
  ///
  /// In en, this message translates to:
  /// **'Educational disclaimer'**
  String get educationTitle;

  /// No description provided for @independenceTitle.
  ///
  /// In en, this message translates to:
  /// **'Independent application'**
  String get independenceTitle;
}

class _StringsDelegate extends LocalizationsDelegate<Strings> {
  const _StringsDelegate();

  @override
  Future<Strings> load(Locale locale) {
    return SynchronousFuture<Strings>(lookupStrings(locale));
  }

  @override
  bool isSupported(Locale locale) =>
      <String>['en', 'fr'].contains(locale.languageCode);

  @override
  bool shouldReload(_StringsDelegate old) => false;
}

Strings lookupStrings(Locale locale) {
  // Lookup logic when only language code is specified.
  switch (locale.languageCode) {
    case 'en':
      return StringsEn();
    case 'fr':
      return StringsFr();
  }

  throw FlutterError(
    'Strings.delegate failed to load unsupported locale "$locale". This is likely '
    'an issue with the localizations generation tool. Please file an issue '
    'on GitHub with a reproducible sample app and the gen-l10n configuration '
    'that was used.',
  );
}
